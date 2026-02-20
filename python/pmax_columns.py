#!/usr/bin/env python3
"""
pmax_columns.py

Show exactly what column keys Google returns for a PMAX asset_group_asset query.
"""

from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException

CONFIG  = "google-ads.yaml"
CUST_ID = "9255741452"   # OAG | Owl & Goose Gifts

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
    LIMIT 1
"""

def main():
    client = GoogleAdsClient.load_from_storage(CONFIG)
    svc    = client.get_service("GoogleAdsService")

    try:
        response = svc.search(customer_id=CUST_ID, query=QUERY)
        rows = list(response)
    except GoogleAdsException as ex:
        for e in ex.failure.errors:
            print(f"API error: {e.message}")
        return

    if not rows:
        print("No rows returned.")
        return

    # The field_mask on the response tells us exactly what Google returned
    field_mask = response.field_mask  # not available on list() — get from iterator

    # Re-run to get the raw SearchResponse with field_mask
    response2 = svc.search(customer_id=CUST_ID, query=QUERY)
    print("\nGoogle API field_mask (exact columns returned):")
    print("=" * 55)
    for i, path in enumerate(sorted(response2.field_mask.paths), 1):
        print(f"  {i:>2}. {path}")
    print("=" * 55)
    print(f"\nTotal columns: {len(response2.field_mask.paths)}")

if __name__ == "__main__":
    main()
