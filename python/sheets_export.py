"""
Google Ads Data -> Google Sheets Export

Queries the Google Ads API for 5 reports and writes each to a separate tab
in the "Google Ads Data" Google Sheet:
  1. RSA Enabled
  2. RSA Paused
  3. RSA Removed
  4. PMax Assets
  5. PMax Listing Groups

Each row starts with a date column (YYYY-MM-DD).

Prerequisites:
  - pip install gspread google-auth google-ads
  - google-ads.yaml configured
  - sb-3-317917-627351a65078.json service account credentials
  - "Google Ads Data" spreadsheet shared with the service account email
"""

import os
import sys
from datetime import datetime, timedelta

import gspread
from google.oauth2.service_account import Credentials

# Import query functions from existing script
from google_ads_query import (
    load_client,
    get_responsive_search_ads,
    get_pmax_assets,
    get_pmax_listing_groups,
)

# ── Configuration ──────────────────────────────────────────────────────────────
CUSTOMER_ID = "9255741452"
DAYS = 30
SPREADSHEET_NAME = "Google Ads Data"
SERVICE_ACCOUNT_FILE = "sb-3-317917-627351a65078.json"


def connect_sheets():
    """Connect to Google Sheets using service account credentials."""
    creds = Credentials.from_service_account_file(
        os.path.join(os.path.dirname(__file__), SERVICE_ACCOUNT_FILE),
        scopes=[
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ],
    )
    client = gspread.authorize(creds)
    return client.open(SPREADSHEET_NAME)


def get_or_create_worksheet(spreadsheet, title, rows=1000, cols=26):
    """Get an existing worksheet by title, or create it. Clears it either way."""
    try:
        ws = spreadsheet.worksheet(title)
        ws.clear()
    except gspread.exceptions.WorksheetNotFound:
        ws = spreadsheet.add_worksheet(title=title, rows=rows, cols=cols)
    return ws


def build_rsa_rows(rsa_ads, status_filter, today_str):
    """
    Build header + data rows for one RSA status tab.
    One row per ad (wide format).
    """
    filtered = [ad for ad in rsa_ads if ad["status"] == status_filter]

    # Determine max headline / description count across all ads in this set
    max_headlines = max((len(ad["headlines"]) for ad in filtered), default=0)
    max_descriptions = max((len(ad["descriptions"]) for ad in filtered), default=0)

    # Header row
    header = ["Date", "Campaign", "Ad Group", "Ad ID", "Ad Strength", "Status"]
    header += [f"Headline {i+1}" for i in range(max_headlines)]
    header += [f"Description {i+1}" for i in range(max_descriptions)]

    rows = [header]

    for ad in filtered:
        row = [
            today_str,
            ad["campaign_name"],
            ad["ad_group_name"],
            str(ad["ad_id"]),
            ad["ad_strength"],
            ad["status"],
        ]
        # Headlines
        for i in range(max_headlines):
            if i < len(ad["headlines"]):
                row.append(ad["headlines"][i]["text"])
            else:
                row.append("")
        # Descriptions
        for i in range(max_descriptions):
            if i < len(ad["descriptions"]):
                row.append(ad["descriptions"][i]["text"])
            else:
                row.append("")
        rows.append(row)

    return rows


def build_pmax_asset_rows(assets, today_str):
    """
    Build header + data rows for PMax Assets tab.
    One row per date + campaign + asset group.
    All text/name values are semicolon-separated in a single cell.
    Status and Field Type columns are omitted.
    """
    header = ["Date", "Campaign", "Asset Group", "Text / Name"]
    rows = [header]

    # Group assets by (campaign, asset_group)
    groups = {}
    for a in assets:
        key = (a["campaign_name"], a["asset_group_name"])
        groups.setdefault(key, []).append(a)

    for (campaign, asset_group), group_assets in groups.items():
        texts = []
        for a in group_assets:
            if a["text"]:
                texts.append(a["text"])
            elif a["image_url"]:
                size_kb = a["image_file_size"] / 1024 if a["image_file_size"] else 0
                texts.append(f"{a['asset_name'] or 'Unnamed'} ({size_kb:.0f} KB)")
            elif a["youtube_video_id"]:
                texts.append(a["youtube_video_title"] or "Unnamed")
            else:
                texts.append(a["asset_name"] or "Unnamed")

        rows.append([
            today_str,
            campaign,
            asset_group,
            "; ".join(texts),
        ])

    return rows


def build_pmax_resource_rows(assets, today_str):
    """
    Build header + data rows for PMax Resources tab.
    One row per asset that has a URL (images and videos).
    """
    header = ["Date", "Campaign", "Asset Group", "Text / Name", "URL"]
    rows = [header]

    for a in assets:
        if a["image_url"]:
            size_kb = a["image_file_size"] / 1024 if a["image_file_size"] else 0
            display = f"{a['asset_name'] or 'Unnamed'} ({size_kb:.0f} KB)"
            url = a["image_url"]
        elif a["youtube_video_id"]:
            display = a["youtube_video_title"] or "Unnamed"
            url = f"https://www.youtube.com/watch?v={a['youtube_video_id']}"
        else:
            continue

        rows.append([
            today_str,
            a["campaign_name"],
            a["asset_group_name"],
            display,
            url,
        ])

    return rows


def build_pmax_listing_rows(listing_groups, today_str):
    """
    Build header + data rows for PMax Listing Groups tab.
    One row per listing group filter.
    """
    header = [
        "Date", "Campaign", "Asset Group", "Filter Type",
        "Dimension Type", "Dimension Value",
    ]
    rows = [header]

    for lg in listing_groups:
        filter_type = lg["filter_type"]
        if filter_type == "UNIT_EXCLUDED":
            continue

        if filter_type == "SUBDIVISION":
            display_type = lg["dimension_type"] or "(Root)"
            display_value = lg["dimension_value"] or ""
        elif filter_type == "UNIT_INCLUDED":
            display_type = lg["dimension_type"] or "Everything else"
            display_value = lg["dimension_value"] or ""
        else:
            display_type = lg["dimension_type"] or "N/A"
            display_value = lg["dimension_value"] or "N/A"

        rows.append([
            today_str,
            lg["campaign_name"],
            lg["asset_group_name"],
            filter_type,
            display_type,
            display_value,
        ])

    return rows


def write_rows_to_sheet(worksheet, rows):
    """Write all rows to a worksheet in one batch update."""
    if len(rows) <= 1:
        # Only header, no data
        worksheet.update(range_name="A1", values=rows)
        return 0
    worksheet.update(range_name="A1", values=rows)
    return len(rows) - 1  # exclude header


def main():
    print("=" * 60)
    print("Google Ads → Google Sheets Export")
    print("=" * 60)

    today_str = datetime.now().strftime("%Y-%m-%d")
    print(f"\nDate stamp: {today_str}")

    # ── 1. Query the Google Ads API ────────────────────────────────────────────
    print("\nConnecting to Google Ads API...")
    ga_client = load_client(
        os.path.join(os.path.dirname(__file__), "google-ads.yaml")
    )
    customer_id = CUSTOMER_ID.replace("-", "")

    print(f"Fetching RSA data (last {DAYS} days)...")
    rsa_ads = get_responsive_search_ads(ga_client, customer_id, DAYS)
    rsa_enabled = [a for a in rsa_ads if a["status"] == "ENABLED"]
    rsa_paused = [a for a in rsa_ads if a["status"] == "PAUSED"]
    rsa_removed = [a for a in rsa_ads if a["status"] == "REMOVED"]
    print(f"  Found {len(rsa_enabled)} enabled, {len(rsa_paused)} paused, {len(rsa_removed)} removed RSAs")

    print("Fetching PMax assets...")
    pmax_assets = get_pmax_assets(ga_client, customer_id)
    print(f"  Found {len(pmax_assets)} PMax assets")

    print("Fetching PMax listing groups...")
    pmax_listings = get_pmax_listing_groups(ga_client, customer_id)
    print(f"  Found {len(pmax_listings)} PMax listing group filters")

    # ── 2. Connect to Google Sheets ────────────────────────────────────────────
    print(f"\nConnecting to Google Sheets ('{SPREADSHEET_NAME}')...")
    spreadsheet = connect_sheets()

    # ── 3. Build rows for each tab ─────────────────────────────────────────────
    tabs = [
        ("RSA Enabled", build_rsa_rows(rsa_ads, "ENABLED", today_str)),
        ("RSA Paused", build_rsa_rows(rsa_ads, "PAUSED", today_str)),
        ("RSA Removed", build_rsa_rows(rsa_ads, "REMOVED", today_str)),
        ("PMax Assets", build_pmax_asset_rows(pmax_assets, today_str)),
        ("PMax Listing Groups", build_pmax_listing_rows(pmax_listings, today_str)),
    ]

    # ── 4. Write each tab ──────────────────────────────────────────────────────
    for tab_name, rows in tabs:
        print(f"\nWriting '{tab_name}'...")
        ws = get_or_create_worksheet(spreadsheet, tab_name)
        count = write_rows_to_sheet(ws, rows)
        print(f"  ✓ {count} data row(s) written")

    # Optionally remove the default "Sheet1" if it exists and is empty
    try:
        default_sheet = spreadsheet.worksheet("Sheet1")
        if default_sheet.row_count <= 1 or default_sheet.get_all_values() == []:
            spreadsheet.del_worksheet(default_sheet)
            print("\nRemoved empty default 'Sheet1' tab.")
    except gspread.exceptions.WorksheetNotFound:
        pass

    print("\n" + "=" * 60)
    print("Done! All 5 tabs updated in Google Sheets.")
    print("=" * 60)


if __name__ == "__main__":
    main()
