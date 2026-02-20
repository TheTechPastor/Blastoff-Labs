#!/usr/bin/env python3
"""
pmax_itemid_probe.py — show all listing group filter rows and item ID fields for OAG PMAX.
"""

from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException

CONFIG  = "google-ads.yaml"
CUST_ID = "9255741452"   # OAG | Owl & Goose Gifts

def main():
    client = GoogleAdsClient.load_from_storage(CONFIG)
    svc    = client.get_service("GoogleAdsService")

    # --- 1. Listing group filters (all rows, no limit) ---
    print("\n" + "=" * 70)
    print("1. asset_group_listing_group_filter — all rows")
    print("=" * 70)

    q1 = """
        SELECT
            campaign.id,
            campaign.name,
            campaign.advertising_channel_type,
            asset_group.id,
            asset_group.name,
            asset_group_listing_group_filter.id,
            asset_group_listing_group_filter.type,
            asset_group_listing_group_filter.case_value.product_item_id.value,
            asset_group_listing_group_filter.case_value.product_brand.value,
            asset_group_listing_group_filter.case_value.product_type.value,
            asset_group_listing_group_filter.case_value.product_type.level,
            asset_group_listing_group_filter.case_value.product_custom_attribute.value,
            asset_group_listing_group_filter.case_value.product_custom_attribute.index,
            asset_group_listing_group_filter.case_value.product_category.category_id,
            asset_group_listing_group_filter.parent_listing_group_filter
        FROM asset_group_listing_group_filter
        WHERE campaign.advertising_channel_type = 'PERFORMANCE_MAX'
        ORDER BY campaign.name, asset_group.name
    """
    try:
        rows = list(svc.search(customer_id=CUST_ID, query=q1))
        print(f"Total rows: {len(rows)}\n")
        for row in rows:
            lgf = row.asset_group_listing_group_filter
            cv  = lgf.case_value
            item_id   = cv.product_item_id.value   or ""
            brand     = cv.product_brand.value      or ""
            ptype     = cv.product_type.value       or ""
            cat_id    = cv.product_category.category_id or ""
            custom    = cv.product_custom_attribute.value or ""
            print(f"  campaign={row.campaign.name!r:<35} ag={row.asset_group.name!r:<25} "
                  f"type={lgf.type_.name:<16} "
                  f"item_id={item_id!r:<20} brand={brand!r:<15} "
                  f"ptype={ptype!r:<15} cat={cat_id!r:<10} custom={custom!r}")
    except GoogleAdsException as ex:
        for e in ex.failure.errors:
            print(f"  API error: {e.message}")

    # --- 2. Shopping performance view with item segments ---
    print("\n" + "=" * 70)
    print("2. shopping_performance_view — item-level segments")
    print("=" * 70)

    q2 = """
        SELECT
            campaign.id,
            campaign.name,
            campaign.advertising_channel_type,
            segments.product_item_id,
            segments.product_title,
            segments.product_type_l1,
            segments.product_brand,
            metrics.impressions,
            metrics.clicks,
            metrics.cost_micros
        FROM shopping_performance_view
        WHERE campaign.advertising_channel_type = 'PERFORMANCE_MAX'
          AND metrics.impressions > 0
        ORDER BY metrics.impressions DESC
        LIMIT 10
    """
    try:
        rows = list(svc.search(customer_id=CUST_ID, query=q2))
        print(f"Total rows: {len(rows)}\n")
        for row in rows:
            seg = row.segments
            print(f"  item_id={seg.product_item_id!r:<30} "
                  f"title={seg.product_title!r:<40} "
                  f"brand={seg.product_brand!r:<20} "
                  f"impr={row.metrics.impressions}")
    except GoogleAdsException as ex:
        for e in ex.failure.errors:
            print(f"  API error: {e.message}")

if __name__ == "__main__":
    main()
