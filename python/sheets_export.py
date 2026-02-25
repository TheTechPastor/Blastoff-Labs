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
  - sb-3-317917-627351a65078.json service account key in the same directory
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
SERVICE_ACCOUNT_FILE = "sb-3-317917-00a6eaab52ef.json"


def connect_sheets(spreadsheet_name=SPREADSHEET_NAME):
    """Connect to Google Sheets using service account credentials."""
    creds = Credentials.from_service_account_file(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), SERVICE_ACCOUNT_FILE),
        scopes=[
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ],
    )
    gc = gspread.authorize(creds)
    return gc.open(spreadsheet_name)


def shorten_campaign_name(campaign_name):
    """Shorten a campaign name for Google Sheets display.

    Takes the part before the first '|', strips leading/trailing spaces,
    collapses internal spaces to single spaces, and lowercases 'PMAX'.
    e.g. '500 G-PMAX | BASELINE PERFORMERS | tROAS' -> '500 G-pmax'
    """
    short = campaign_name.split("|")[0].strip()
    short = " ".join(short.split())  # collapse multiple spaces to one
    short = short.replace("PMAX", "pmax")
    return short


def get_or_create_worksheet(spreadsheet, title, rows=1000, cols=26, clear=True):
    """Get an existing worksheet by title, or create it.

    If clear=True (default), wipes the sheet before returning.
    Pass clear=False when you intend to prepend data instead.
    """
    try:
        ws = spreadsheet.worksheet(title)
        if clear:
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
    Build header + data rows for PMax Assets CSV.
    One row per asset, sorted by asset group then field type.
    """
    header = ["Date", "Campaign", "Asset Group", "Field Type", "Headlines"]
    rows = [header]

    sorted_assets = sorted(assets, key=lambda a: (a["asset_group_name"], a["field_type"]))

    for a in sorted_assets:
        if a["text"]:
            value = a["text"]
        elif a["image_url"]:
            size_kb = a["image_file_size"] / 1024 if a["image_file_size"] else 0
            value = f"{a['asset_name'] or 'Unnamed'} ({size_kb:.0f} KB)"
        elif a["youtube_video_id"]:
            value = a["youtube_video_title"] or f"https://www.youtube.com/watch?v={a['youtube_video_id']}"
        else:
            value = a["asset_name"] or "Unnamed"

        rows.append([
            today_str,
            a["campaign_name"],
            a["asset_group_name"],
            a["field_type"],
            value,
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


def build_pmax_asset_rows_for_sheets(assets, today_str):
    """
    Build header + data rows for PMax Assets tab (Sheets version).

    One row per asset, sorted by asset group then field type.
    Shortened campaign name, no status column.
    Text assets show the text; image/video assets show =IMAGE("url") inline.
    """
    header = ["Date", "Campaign", "Asset Group", "Field Type", "Headlines"]
    rows = [header]

    sorted_assets = sorted(assets, key=lambda a: (a["asset_group_name"], a["field_type"]))

    for a in sorted_assets:
        campaign = shorten_campaign_name(a["campaign_name"])
        field_type = a["field_type"]

        if a["text"]:
            value = a["text"]
        elif a["image_url"]:
            value = f'=IMAGE("{a["image_url"]}")'
        elif a["youtube_video_id"]:
            thumb_url = f"https://img.youtube.com/vi/{a['youtube_video_id']}/hqdefault.jpg"
            value = f'=IMAGE("{thumb_url}")'
        else:
            value = a["asset_name"] or "Unnamed"

        rows.append([today_str, campaign, a["asset_group_name"], field_type, value])

    return rows


def build_pmax_listing_rows_for_sheets(listing_groups, today_str):
    """
    Build header + data rows for PMax Listing Groups tab (Sheets version).

    Shortened campaign name, no status column.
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

        campaign = shorten_campaign_name(lg["campaign_name"])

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
            campaign,
            lg["asset_group_name"],
            filter_type,
            display_type,
            display_value,
        ])

    return rows


def write_rows_to_sheet(worksheet, rows):
    """Write all rows to a worksheet in one batch update.

    Uses USER_ENTERED so that =IMAGE() and other formulas are evaluated.
    """
    if len(rows) <= 1:
        # Only header, no data
        worksheet.update(range_name="A1", values=rows, value_input_option="USER_ENTERED")
        return 0
    worksheet.update(range_name="A1", values=rows, value_input_option="USER_ENTERED")
    return len(rows) - 1  # exclude header


def prepend_rows_to_sheet(worksheet, rows):
    """Prepend new data rows at the top of a worksheet, below the header.

    New data appears above any previously written rows so the most recent
    run is always visible first.  The header from *rows* is always used.

    Returns the number of new data rows written.
    """
    if len(rows) <= 1:
        # Only a header — nothing to prepend; ensure header exists
        worksheet.update(range_name="A1", values=rows, value_input_option="USER_ENTERED")
        return 0

    header   = rows[0]
    new_data = rows[1:]

    existing = worksheet.get_all_values()
    old_data = existing[1:] if existing else []  # skip old header

    combined = [header] + new_data + old_data
    worksheet.update(range_name="A1", values=combined, value_input_option="USER_ENTERED")
    return len(new_data)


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
