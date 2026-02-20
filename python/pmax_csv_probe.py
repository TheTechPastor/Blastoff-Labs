#!/usr/bin/env python3
"""
Probe which FROM tables support: date + campaign + sku + asset_group together.
"""

from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException

CONFIG  = "google-ads.yaml"
CUST_ID = "9255741452"   # OAG | Owl & Goose Gifts

def try_query(svc, label, query):
    print(f"\n{'=' * 60}")
    print(f"TABLE: {label}")
    print('=' * 60)
    try:
        rows = list(svc.search(customer_id=CUST_ID, query=query))
        print(f"  OK — {len(rows)} row(s)")
        for row in rows[:3]:
            seg  = row.segments
            camp = row.campaign
            ag_name = row.asset_group.name if hasattr(row, 'asset_group') else 'N/A'
            m    = row.metrics
            print(f"    date={seg.date}  campaign={camp.name!r}  "
                  f"ag={ag_name!r}  "
                  f"sku={seg.product_item_id!r}  "
                  f"impr={m.impressions}  clicks={m.clicks}  "
                  f"cost=${m.cost_micros/1e6:.2f}  conv={m.conversions:.1f}")
    except GoogleAdsException as ex:
        for e in ex.failure.errors:
            print(f"  API error: {e.message}")

def main():
    client = GoogleAdsClient.load_from_storage(CONFIG)
    svc    = client.get_service("GoogleAdsService")

    # Option 1: asset_group_product_group_view
    try_query(svc, "asset_group_product_group_view", """
        SELECT
            segments.date,
            campaign.name,
            campaign.advertising_channel_type,
            asset_group.name,
            segments.product_item_id,
            metrics.impressions,
            metrics.clicks,
            metrics.cost_micros,
            metrics.conversions
        FROM asset_group_product_group_view
        WHERE campaign.advertising_channel_type = 'PERFORMANCE_MAX'
          AND segments.date DURING LAST_30_DAYS
          AND metrics.impressions > 0
        ORDER BY segments.date DESC, campaign.name, asset_group.name
        LIMIT 3
    """)

    # Option 2: shopping_performance_view with asset_group required
    try_query(svc, "shopping_performance_view (with asset_group.name)", """
        SELECT
            segments.date,
            campaign.name,
            campaign.advertising_channel_type,
            asset_group.name,
            segments.product_item_id,
            metrics.impressions,
            metrics.clicks,
            metrics.cost_micros,
            metrics.conversions
        FROM shopping_performance_view
        WHERE campaign.advertising_channel_type = 'PERFORMANCE_MAX'
          AND segments.date DURING LAST_30_DAYS
          AND metrics.impressions > 0
        ORDER BY segments.date DESC, campaign.name
        LIMIT 3
    """)

if __name__ == "__main__":
    main()
