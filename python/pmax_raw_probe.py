#!/usr/bin/env python3
"""
pmax_raw_probe.py

Fetch exactly 1 asset_group_asset row from a PMAX campaign and dump
every field as raw Python values — no formatting, no filtering.
"""

import pprint
from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException

CONFIG   = "google-ads.yaml"
CUST_ID  = "9255741452"   # OAG | Owl & Goose Gifts

QUERY = """
    SELECT
        campaign.id,
        campaign.name,
        campaign.status,
        campaign.advertising_channel_type,
        asset_group.id,
        asset_group.name,
        asset_group.status,
        asset_group.final_urls,
        asset_group.final_mobile_urls,
        asset_group.path1,
        asset_group.path2,
        asset_group_asset.asset,
        asset_group_asset.field_type,
        asset_group_asset.status,
        asset.id,
        asset.name,
        asset.type,
        asset.text_asset.text,
        asset.image_asset.full_size.url,
        asset.image_asset.full_size.width_pixels,
        asset.image_asset.full_size.height_pixels,
        asset.image_asset.file_size,
        asset.image_asset.mime_type,
        asset.youtube_video_asset.youtube_video_id,
        asset.youtube_video_asset.youtube_video_title,
        asset.final_urls,
        asset.resource_name
    FROM asset_group_asset
    WHERE campaign.advertising_channel_type = 'PERFORMANCE_MAX'
    ORDER BY campaign.name, asset_group.name, asset_group_asset.field_type
    LIMIT 1
"""

QUERY_ALL_FIELDS = """
    SELECT
        campaign.id,
        campaign.name,
        campaign.status,
        campaign.advertising_channel_type,
        asset_group.id,
        asset_group.name,
        asset_group.status,
        asset_group.final_urls,
        asset_group.final_mobile_urls,
        asset_group.path1,
        asset_group.path2,
        asset_group_asset.asset,
        asset_group_asset.field_type,
        asset_group_asset.status,
        asset.id,
        asset.name,
        asset.type,
        asset.text_asset.text,
        asset.image_asset.full_size.url,
        asset.image_asset.full_size.width_pixels,
        asset.image_asset.full_size.height_pixels,
        asset.image_asset.file_size,
        asset.image_asset.mime_type,
        asset.youtube_video_asset.youtube_video_id,
        asset.youtube_video_asset.youtube_video_title,
        asset.final_urls,
        asset.resource_name
    FROM asset_group_asset
    WHERE campaign.advertising_channel_type = 'PERFORMANCE_MAX'
    ORDER BY campaign.name, asset_group.name, asset_group_asset.field_type
    LIMIT 1
"""

def main():
    client = GoogleAdsClient.load_from_storage(CONFIG)
    svc    = client.get_service("GoogleAdsService")

    try:
        response = svc.search(customer_id=CUST_ID, query=QUERY)
    except GoogleAdsException as ex:
        print("API error:")
        for e in ex.failure.errors:
            print(f"  {e.message}")
        return

    rows = list(response)
    if not rows:
        print("No PMAX asset_group_asset rows found for this account.")
        return

    row = rows[0]

    print("\n" + "=" * 70)
    print("RAW PMAX ASSET GROUP ASSET — 1 RECORD")
    print("=" * 70)

    print("\n--- campaign ---")
    c = row.campaign
    pprint.pprint({
        "resource_name":              c.resource_name,
        "id":                         c.id,
        "name":                       c.name,
        "status":                     c.status.name,
        "advertising_channel_type":   c.advertising_channel_type.name,
    })

    print("\n--- asset_group ---")
    ag = row.asset_group
    pprint.pprint({
        "resource_name":      ag.resource_name,
        "id":                 ag.id,
        "name":               ag.name,
        "status":             ag.status.name,
        "final_urls":         list(ag.final_urls),
        "final_mobile_urls":  list(ag.final_mobile_urls),
        "path1":              ag.path1,
        "path2":              ag.path2,
    })

    print("\n--- asset_group_asset ---")
    aga = row.asset_group_asset
    pprint.pprint({
        "resource_name": aga.resource_name,
        "asset":         aga.asset,
        "field_type":    aga.field_type.name,
        "status":        aga.status.name,
    })

    print("\n--- asset ---")
    a = row.asset
    asset_dict = {
        "resource_name": a.resource_name,
        "id":            a.id,
        "name":          a.name,
        "type":          a.type_.name,
        "final_urls":    list(a.final_urls),
    }

    if a.text_asset and a.text_asset.text:
        asset_dict["text_asset.text"] = a.text_asset.text

    if a.image_asset:
        img = a.image_asset
        asset_dict["image_asset.file_size"]              = img.file_size
        asset_dict["image_asset.mime_type"]              = img.mime_type.name if img.mime_type else None
        if img.full_size:
            asset_dict["image_asset.full_size.url"]          = img.full_size.url
            asset_dict["image_asset.full_size.width_pixels"]  = img.full_size.width_pixels
            asset_dict["image_asset.full_size.height_pixels"] = img.full_size.height_pixels

    if a.youtube_video_asset:
        yt = a.youtube_video_asset
        asset_dict["youtube_video_asset.youtube_video_id"]    = yt.youtube_video_id
        asset_dict["youtube_video_asset.youtube_video_title"] = yt.youtube_video_title

    pprint.pprint(asset_dict)

    print("\n" + "=" * 70)
    print(f"Total rows available (LIMIT 1 shown): query returned {len(rows)} row(s)")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()
