"""
Google Ads Multi-Customer CSV Export to Google Drive

Queries multiple Google Ads customer accounts and writes CSV files
organized by client code and campaign into Google Drive folders.

Output structure:
  {base_path}/{client_code}/{campaign_label}/rsa_enabled.csv
  {base_path}/{client_code}/{campaign_label}/rsa_paused.csv
  {base_path}/{client_code}/{campaign_label}/rsa_removed.csv
  {base_path}/{client_code}/{campaign_label}/pmax_assets.csv
  {base_path}/{client_code}/{campaign_label}/pmax_resources.csv
  {base_path}/{client_code}/{campaign_label}/pmax_listing_groups.csv

Campaign folder names are auto-derived from the Google Ads campaign name
by taking the text before the first "|" character (e.g.,
"500 G-PMAX | BASELINE PERFORMERS | ..." -> "500 G-PMAX").

Prerequisites:
  - google-ads.yaml configured with MCC login_customer_id
  - clients_config.json with client/campaign mappings
  - Google Drive desktop app syncing to the configured base_path

Usage:
    python csv_export.py                    # Export all clients
    python csv_export.py --client OAG       # Export single client
    python csv_export.py --dry-run          # Show what would be written
"""

import argparse
import csv
import json
import os
import sys
from datetime import datetime

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from google_ads_query import (
    load_client,
    get_responsive_search_ads,
    get_pmax_assets,
    get_pmax_listing_groups,
)
from sheets_export import (
    build_rsa_rows,
    build_pmax_asset_rows,
    build_pmax_resource_rows,
    build_pmax_listing_rows,
    build_pmax_asset_rows_for_sheets,
    build_pmax_listing_rows_for_sheets,
    connect_sheets,
    get_or_create_worksheet,
    write_rows_to_sheet,
    prepend_rows_to_sheet,
)

CONFIG_FILE = os.path.join(SCRIPT_DIR, "clients_config.json")


def load_config(config_path=CONFIG_FILE):
    """Load and validate the clients configuration file."""
    with open(config_path, "r") as f:
        config = json.load(f)

    for key in ("base_path", "clients"):
        if key not in config:
            raise ValueError(f"Missing required key '{key}' in {config_path}")

    if not os.path.isdir(config["base_path"]):
        raise ValueError(
            f"base_path does not exist: {config['base_path']}\n"
            f"Is Google Drive syncing?"
        )

    for code, client in config["clients"].items():
        if "customer_id" not in client:
            raise ValueError(f"Client '{code}' missing 'customer_id'")

    return config


def campaign_folder_name(campaign_name):
    """Derive a folder name from a Google Ads campaign name.

    Takes the text before the first '|' and strips whitespace.
    e.g. "500 G-PMAX | BASELINE PERFORMERS | tROAS" -> "500 G-PMAX"
    """
    return campaign_name.split("|")[0].strip()


def group_by_campaign(records):
    """Group API records by their derived campaign folder name.

    Args:
        records: List of dicts, each with a "campaign_name" key.

    Returns:
        Dict of {folder_label: [records...]}
    """
    groups = {}
    for record in records:
        folder = campaign_folder_name(record["campaign_name"])
        groups.setdefault(folder, []).append(record)
    return groups


def write_csv(filepath, rows):
    """Write rows (header + data) to a CSV file, creating directories as needed."""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(rows)
    return len(rows) - 1  # exclude header


def prepend_csv(filepath, rows):
    """Prepend new data rows to an existing CSV file (below its header).

    If the file doesn't exist yet, behaves like write_csv.
    The header row from *rows* is always used.  New data rows are inserted
    right after the header, followed by any previous data rows.
    """
    header = rows[0]
    new_data = rows[1:]

    old_data = []
    if os.path.exists(filepath):
        with open(filepath, "r", newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            existing = list(reader)
            if existing:
                old_data = existing[1:]  # skip old header

    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(new_data)
        writer.writerows(old_data)

    return len(new_data)


def export_campaign_csvs(folder_path, rsa_ads, pmax_assets, pmax_listings, today_str):
    """Write all 6 CSV files for a single campaign folder.

    pmax_assets.csv and pmax_resources.csv prepend new data to existing files
    so the most recent run is always at the top.

    Returns:
        Dict of {filename: row_count}
    """
    results = {}

    for status, filename in [("ENABLED", "rsa_enabled.csv"),
                             ("PAUSED", "rsa_paused.csv"),
                             ("REMOVED", "rsa_removed.csv")]:
        rows = build_rsa_rows(rsa_ads, status, today_str)
        results[filename] = write_csv(os.path.join(folder_path, filename), rows)

    rows = build_pmax_asset_rows(pmax_assets, today_str)
    results["pmax_assets.csv"] = prepend_csv(
        os.path.join(folder_path, "pmax_assets.csv"), rows
    )

    rows = build_pmax_resource_rows(pmax_assets, today_str)
    results["pmax_resources.csv"] = prepend_csv(
        os.path.join(folder_path, "pmax_resources.csv"), rows
    )

    rows = build_pmax_listing_rows(pmax_listings, today_str)
    results["pmax_listing_groups.csv"] = write_csv(
        os.path.join(folder_path, "pmax_listing_groups.csv"), rows
    )

    return results


def write_pmax_to_sheets(spreadsheet_name, pmax_assets, pmax_listings, today_str):
    """Write PMax Assets and PMax Listing Groups tabs to a Google Sheet.

    Campaign names are shortened (e.g. '500 G-PMAX | ...' -> '500G-pmax').
    Image URL cells use =IMAGE("url") formulas.
    """
    spreadsheet = connect_sheets(spreadsheet_name)

    tabs = [
        ("PMax Assets", build_pmax_asset_rows_for_sheets(pmax_assets, today_str)),
        ("PMax Listing Groups", build_pmax_listing_rows_for_sheets(pmax_listings, today_str)),
    ]

    for tab_name, rows in tabs:
        ws = get_or_create_worksheet(spreadsheet, tab_name, clear=False)
        count = prepend_rows_to_sheet(ws, rows)
        print(f"    Sheets '{tab_name}': {count} new row(s) prepended")


def process_client(ga_client, client_code, client_config, base_path, days, today_str):
    """Query and export all data for a single client."""
    customer_id = client_config["customer_id"].replace("-", "")
    description = client_config.get("description", client_code)

    print(f"\n{'=' * 60}")
    print(f"Processing: {client_code} ({description})")
    print(f"  Customer ID: {customer_id}")
    print(f"{'=' * 60}")

    print(f"  Fetching RSA data (last {days} days)...")
    rsa_ads = get_responsive_search_ads(ga_client, customer_id, days)
    print(f"    Found {len(rsa_ads)} RSA(s)")

    print(f"  Fetching PMax assets...")
    pmax_assets = get_pmax_assets(ga_client, customer_id)
    print(f"    Found {len(pmax_assets)} PMax asset(s)")

    print(f"  Fetching PMax listing groups...")
    pmax_listings = get_pmax_listing_groups(ga_client, customer_id)
    print(f"    Found {len(pmax_listings)} listing group filter(s)")

    rsa_groups = group_by_campaign(rsa_ads)
    asset_groups = group_by_campaign(pmax_assets)
    listing_groups = group_by_campaign(pmax_listings)

    all_folders = sorted(
        set(rsa_groups) | set(asset_groups) | set(listing_groups)
    )

    if not all_folders:
        print("  No campaign data found.")
        return

    for folder_label in all_folders:
        folder_path = os.path.join(base_path, client_code, folder_label)
        print(f"\n  Writing: {client_code}/{folder_label}/")

        results = export_campaign_csvs(
            folder_path=folder_path,
            rsa_ads=rsa_groups.get(folder_label, []),
            pmax_assets=asset_groups.get(folder_label, []),
            pmax_listings=listing_groups.get(folder_label, []),
            today_str=today_str,
        )

        for filename, count in results.items():
            print(f"    {filename}: {count} row(s)")

    # ── Google Sheets export (PMax only) ──────────────────────────────────────
    spreadsheet_name = client_config.get("spreadsheet_name")
    if spreadsheet_name:
        print(f"\n  Writing PMax data to Google Sheet '{spreadsheet_name}'...")
        try:
            write_pmax_to_sheets(spreadsheet_name, pmax_assets, pmax_listings, today_str)
        except Exception as e:
            print(f"  WARNING: Could not write to Google Sheets: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Export Google Ads data to CSV files on Google Drive"
    )
    parser.add_argument(
        "--client",
        help="Process only this client code (e.g., OAG). Default: all clients.",
    )
    parser.add_argument(
        "--config", default=CONFIG_FILE,
        help=f"Path to config file (default: clients_config.json)",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Show config and planned folder structure without querying the API",
    )
    args = parser.parse_args()

    print("=" * 60)
    print("Google Ads CSV Export to Google Drive")
    print("=" * 60)

    try:
        config = load_config(args.config)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as e:
        print(f"\nConfiguration error: {e}")
        return 1

    base_path = config["base_path"]
    days = config.get("days", 30)
    today_str = datetime.now().strftime("%Y-%m-%d")

    print(f"\nBase path: {base_path}")
    print(f"Date stamp: {today_str}")
    print(f"Lookback: {days} days")

    if args.client:
        if args.client not in config["clients"]:
            print(f"\nError: Client '{args.client}' not found in config.")
            print(f"Available: {', '.join(config['clients'].keys())}")
            return 1
        clients_to_process = {args.client: config["clients"][args.client]}
    else:
        clients_to_process = config["clients"]

    print(f"Clients: {', '.join(clients_to_process.keys())}")

    if args.dry_run:
        print("\n** DRY RUN — no API calls, no files written **")
        for code, client_conf in clients_to_process.items():
            desc = client_conf.get("description", code)
            cid = client_conf["customer_id"]
            print(f"\n  {code} ({desc}) — customer {cid}")
            print(f"    Output: {base_path}{code}/<campaign>/")
            print(f"    Files per campaign: rsa_enabled.csv, rsa_paused.csv, "
                  f"rsa_removed.csv, pmax_assets.csv, pmax_resources.csv, "
                  f"pmax_listing_groups.csv")
        print("\nRun without --dry-run to query the API and write CSVs.")
        return 0

    print("\nConnecting to Google Ads API...")
    try:
        ga_client = load_client(os.path.join(SCRIPT_DIR, "google-ads.yaml"))
    except Exception as e:
        print(f"\nFailed to load Google Ads client: {e}")
        return 1

    errors = []
    for client_code, client_config in clients_to_process.items():
        try:
            process_client(
                ga_client, client_code, client_config,
                base_path, days, today_str,
            )
        except Exception as e:
            print(f"\n  ERROR processing {client_code}: {e}")
            errors.append((client_code, str(e)))

    print(f"\n{'=' * 60}")
    if errors:
        print(f"Completed with {len(errors)} error(s):")
        for code, msg in errors:
            print(f"  {code}: {msg}")
        return 1
    else:
        print("All clients exported successfully.")
        return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
