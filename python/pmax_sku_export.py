#!/usr/bin/env python3
"""
pmax_sku_export.py

Export PMAX asset group → SKU mapping for all accounts that have PMAX campaigns.
Only SKUs where custom_label0 = '1' (the "approved" label) are included.
Columns: campaign, asset_group, shopify_sku

Folder structure:
  Google Ads CSV / {CLIENT} / {campaign_name} / pmax_sku_{customer_id}_{timestamp}.csv

One combined all-accounts CSV is also written to the Google Ads CSV root.
"""

import csv
import os
import re
from collections import defaultdict
from datetime import datetime
from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException

CONFIG = "google-ads.yaml"
MGR_ID = "9839505808"   # Blastoff Advertising™ Inc
GDRIVE = "/Users/michael/Library/CloudStorage/GoogleDrive-michael@blastofflabs.com/Shared drives/Google Ads CSV"

# Map account code → Google Drive client subfolder
FOLDER_MAP = {
    "BCS":   "BCS",
    "CIG":   "CIG",
    "DECO":  "DECO",
    "GOLDS": "GOLDS",
    "MM":    "MM",
    "NOET":  "NOET",
    "OAG":   "OAG",
    "OFLC":  "OFLC",
    "SVTZ":  "SVTZ",
    "TURF":  "TURF",
    "VAULT": "VAULT",
    "WHAC":  "WHAC",
}

QUERY = """
    SELECT
        campaign.name,
        campaign.status,
        campaign.advertising_channel_type,
        asset_group.name,
        asset_group.status,
        asset_group_listing_group_filter.id,
        asset_group_listing_group_filter.type,
        asset_group_listing_group_filter.case_value.product_item_id.value
    FROM asset_group_listing_group_filter
    WHERE campaign.advertising_channel_type = 'PERFORMANCE_MAX'
      AND asset_group_listing_group_filter.type = 'UNIT_INCLUDED'
      AND asset_group.status = 'ENABLED'
    ORDER BY campaign.name, asset_group.name
"""


def safe_dirname(name):
    """Convert a campaign name to a safe folder name."""
    name = name.strip()
    name = re.sub(r'[<>:"/\\|?*]', '', name)   # remove illegal chars
    name = re.sub(r'\s+', ' ', name)            # collapse whitespace
    return name[:80]                             # cap length


def get_approved_item_ids(svc, customer_id):
    """Return set of item IDs where custom_label0 = '1' (the 'approved' label).

    Returns None if the query fails (e.g. no Merchant Center linked), in which
    case the caller should skip filtering rather than silently drop all SKUs.
    """
    query = """
        SELECT
            shopping_product.item_id,
            shopping_product.custom_label0
        FROM shopping_product
        WHERE shopping_product.custom_label0 = '1'
    """
    try:
        rows = list(svc.search(customer_id=str(customer_id), query=query))
        return {row.shopping_product.item_id for row in rows}
    except GoogleAdsException:
        return None


def get_pmax_sku_records(svc, customer_id):
    """Return list of {campaign, asset_group, shopify_sku} dicts filtered to
    approved SKUs (custom_label0 = '1'), or (None, errors) on API failure."""
    try:
        rows = list(svc.search(customer_id=str(customer_id), query=QUERY))
    except GoogleAdsException as ex:
        return None, [e.message for e in ex.failure.errors]

    approved_ids = get_approved_item_ids(svc, customer_id)

    records = []
    for row in rows:
        sku = row.asset_group_listing_group_filter.case_value.product_item_id.value
        if not sku:
            continue
        if approved_ids is not None and sku not in approved_ids:
            continue
        records.append({
            "campaign":    row.campaign.name,
            "asset_group": row.asset_group.name,
            "shopify_sku": sku,
        })
    return records, []


def write_csv(records, path, extra_fields=None):
    """Write records to CSV."""
    fieldnames = ["run_date"] + (extra_fields or []) + ["campaign", "asset_group", "shopify_sku"]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)
    return os.path.abspath(path)


def main():
    client = GoogleAdsClient.load_from_storage(CONFIG)
    svc    = client.get_service("GoogleAdsService")

    # Get all non-manager client accounts
    mgr_rows = list(svc.search(customer_id=MGR_ID, query="""
        SELECT customer_client.id, customer_client.descriptive_name, customer_client.manager
        FROM customer_client
        WHERE customer_client.status = 'ENABLED' AND customer_client.manager = false
        ORDER BY customer_client.descriptive_name
    """))
    all_clients = [(r.customer_client.id, r.customer_client.descriptive_name) for r in mgr_rows]

    now         = datetime.now()
    timestamp   = now.strftime("%Y%m%d_%H%M%S")
    run_date    = now.strftime("%Y-%m-%d")
    all_records = []   # combined across all accounts
    pmax_clients = []

    print(f"\nChecking {len(all_clients)} client accounts for PMAX SKU data...\n")

    for cid, name in all_clients:
        records, errors = get_pmax_sku_records(svc, cid)

        if errors:
            print(f"  {name} — ERROR: {errors[0][:80]}")
            continue

        if not records:
            print(f"  {name} — no PMAX SKUs")
            continue

        # Client folder
        code       = name.split("|")[0].strip().split()[0]
        client_dir = os.path.join(GDRIVE, FOLDER_MAP.get(code, code))

        # Group records by campaign
        by_campaign = defaultdict(list)
        for r in records:
            by_campaign[r["campaign"]].append(r)

        print(f"\n  {name} ({len(records)} SKUs across {len(by_campaign)} campaign(s))")

        for campaign_name, camp_records in sorted(by_campaign.items()):
            for r in camp_records:
                r["run_date"] = run_date
            campaign_dir = os.path.join(client_dir, safe_dirname(campaign_name))
            filename     = f"pmax_sku_{cid}_{timestamp}.csv"
            full_path    = write_csv(camp_records, os.path.join(campaign_dir, filename))
            print(f"    [{len(camp_records):>4} SKUs]  {campaign_name}")
            print(f"             → .../{code}/{safe_dirname(campaign_name)}/{filename}")

        # Tag for combined CSV
        for r in records:
            all_records.append({"account": name, "run_date": run_date, **r})

        pmax_clients.append(name)

    # Combined CSV at root
    if all_records:
        combined_path = os.path.join(GDRIVE, f"pmax_sku_ALL_ACCOUNTS_{timestamp}.csv")
        write_csv(all_records, combined_path, extra_fields=["account"])  # run_date already in records
        print(f"\n  {'─'*60}")
        print(f"  COMBINED — {len(all_records)} total SKUs → pmax_sku_ALL_ACCOUNTS_{timestamp}.csv")

    print(f"\nDone. {len(pmax_clients)} account(s) exported: {', '.join(pmax_clients)}\n")


if __name__ == "__main__":
    main()
