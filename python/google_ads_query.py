"""
Google Ads Query Script

Query Google Ads data for specific customer accounts.

Prerequisites:
1. Install the Google Ads API client: pip install google-ads
2. Have a valid google-ads.yaml configuration file
3. Run google_ads_auth.py first if you don't have a refresh token

Usage:
    python google_ads_query.py
"""

# Check if google-ads is installed and importable
try:
    from google.ads.googleads.client import GoogleAdsClient
    from google.ads.googleads.errors import GoogleAdsException
except ImportError:
    import sys
    import subprocess
    print("google-ads not found, attempting to install...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "google-ads"])
    from google.ads.googleads.client import GoogleAdsClient
    from google.ads.googleads.errors import GoogleAdsException
import os
from datetime import datetime, timedelta


def load_client(config_path: str = "google-ads.yaml") -> GoogleAdsClient:
    """Load the Google Ads client from config file."""
    return GoogleAdsClient.load_from_storage(config_path)


def get_campaigns(client: GoogleAdsClient, customer_id: str, days: int = 30) -> list:
    """
    Get campaign data with performance metrics.

    Args:
        client: GoogleAdsClient instance
        customer_id: Customer ID (without dashes)
        days: Number of days to look back for metrics

    Returns:
        List of campaign data dictionaries
    """
    ga_service = client.get_service("GoogleAdsService")

    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)

    query = f"""
        SELECT
            campaign.id,
            campaign.name,
            campaign.status,
            campaign.advertising_channel_type,
            metrics.impressions,
            metrics.clicks,
            metrics.cost_micros,
            metrics.conversions,
            metrics.ctr,
            metrics.average_cpc
        FROM campaign
        WHERE segments.date BETWEEN '{start_date.strftime('%Y-%m-%d')}'
            AND '{end_date.strftime('%Y-%m-%d')}'
        ORDER BY metrics.impressions DESC
    """

    campaigns = []
    response = ga_service.search(customer_id=customer_id, query=query)

    for row in response:
        campaigns.append({
            "id": row.campaign.id,
            "name": row.campaign.name,
            "status": row.campaign.status.name,
            "channel_type": row.campaign.advertising_channel_type.name,
            "impressions": row.metrics.impressions,
            "clicks": row.metrics.clicks,
            "cost": row.metrics.cost_micros / 1_000_000,
            "conversions": row.metrics.conversions,
            "ctr": row.metrics.ctr * 100,
            "avg_cpc": row.metrics.average_cpc / 1_000_000
        })

    return campaigns


def get_ads(client: GoogleAdsClient, customer_id: str, days: int = 30) -> list:
    """
    Get individual ad data with performance metrics.

    Args:
        client: GoogleAdsClient instance
        customer_id: Customer ID (without dashes)
        days: Number of days to look back for metrics

    Returns:
        List of ad data dictionaries
    """
    ga_service = client.get_service("GoogleAdsService")

    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)

    query = f"""
        SELECT
            ad_group_ad.ad.id,
            ad_group_ad.ad.name,
            ad_group_ad.ad.type,
            ad_group_ad.ad.final_urls,
            ad_group_ad.ad.responsive_search_ad.headlines,
            ad_group_ad.ad.responsive_search_ad.descriptions,
            ad_group_ad.status,
            campaign.name,
            ad_group.name,
            metrics.impressions,
            metrics.clicks,
            metrics.cost_micros,
            metrics.conversions
        FROM ad_group_ad
        WHERE segments.date BETWEEN '{start_date.strftime('%Y-%m-%d')}'
            AND '{end_date.strftime('%Y-%m-%d')}'
            AND ad_group_ad.status != 'REMOVED'
        ORDER BY metrics.impressions DESC
        LIMIT 100
    """

    ads = []
    response = ga_service.search(customer_id=customer_id, query=query)

    for row in response:
        ad = row.ad_group_ad.ad

        headlines = []
        descriptions = []

        if ad.responsive_search_ad:
            headlines = [h.text for h in ad.responsive_search_ad.headlines]
            descriptions = [d.text for d in ad.responsive_search_ad.descriptions]

        ads.append({
            "ad_id": ad.id,
            "ad_name": ad.name,
            "ad_type": ad.type_.name,
            "final_urls": list(ad.final_urls),
            "headlines": headlines,
            "descriptions": descriptions,
            "status": row.ad_group_ad.status.name,
            "campaign": row.campaign.name,
            "ad_group": row.ad_group.name,
            "impressions": row.metrics.impressions,
            "clicks": row.metrics.clicks,
            "cost": row.metrics.cost_micros / 1_000_000,
            "conversions": row.metrics.conversions
        })

    return ads


def get_responsive_search_ads(client: GoogleAdsClient, customer_id: str, days: int = 30) -> list:
    """
    Get Responsive Search Ad (RSA) details including headlines, descriptions,
    pinning positions, ad strength, and path fields.

    Args:
        client: GoogleAdsClient instance
        customer_id: Customer ID (without dashes)
        days: Number of days to look back for metrics

    Returns:
        List of RSA data dictionaries
    """
    ga_service = client.get_service("GoogleAdsService")

    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)

    query = f"""
        SELECT
            ad_group_ad.ad.id,
            ad_group_ad.ad.name,
            ad_group_ad.ad.final_urls,
            ad_group_ad.ad.responsive_search_ad.headlines,
            ad_group_ad.ad.responsive_search_ad.descriptions,
            ad_group_ad.ad.responsive_search_ad.path1,
            ad_group_ad.ad.responsive_search_ad.path2,
            ad_group_ad.ad_strength,
            ad_group_ad.status,
            ad_group_ad.policy_summary.approval_status,
            campaign.id,
            campaign.name,
            ad_group.id,
            ad_group.name,
            metrics.impressions,
            metrics.clicks,
            metrics.cost_micros,
            metrics.conversions,
            metrics.ctr,
            metrics.average_cpc
        FROM ad_group_ad
        WHERE ad_group_ad.ad.type = RESPONSIVE_SEARCH_AD
            AND segments.date BETWEEN '{start_date.strftime('%Y-%m-%d')}'
                AND '{end_date.strftime('%Y-%m-%d')}'
            AND ad_group_ad.status IN ('ENABLED', 'PAUSED', 'REMOVED')
        ORDER BY metrics.impressions DESC
        LIMIT 200
    """

    rsa_ads = []
    response = ga_service.search(customer_id=customer_id, query=query)

    for row in response:
        ad = row.ad_group_ad.ad
        rsa = ad.responsive_search_ad

        headlines = []
        for h in rsa.headlines:
            headlines.append({
                "text": h.text,
                "pinned_field": h.pinned_field.name if h.pinned_field else None
            })

        descriptions = []
        for d in rsa.descriptions:
            descriptions.append({
                "text": d.text,
                "pinned_field": d.pinned_field.name if d.pinned_field else None
            })

        rsa_ads.append({
            "ad_id": ad.id,
            "ad_name": ad.name,
            "final_urls": list(ad.final_urls),
            "headlines": headlines,
            "descriptions": descriptions,
            "path1": rsa.path1,
            "path2": rsa.path2,
            "ad_strength": row.ad_group_ad.ad_strength.name,
            "status": row.ad_group_ad.status.name,
            "approval_status": row.ad_group_ad.policy_summary.approval_status.name,
            "campaign_id": row.campaign.id,
            "campaign_name": row.campaign.name,
            "ad_group_id": row.ad_group.id,
            "ad_group_name": row.ad_group.name,
            "impressions": row.metrics.impressions,
            "clicks": row.metrics.clicks,
            "cost": row.metrics.cost_micros / 1_000_000,
            "conversions": row.metrics.conversions,
            "ctr": row.metrics.ctr * 100,
            "avg_cpc": row.metrics.average_cpc / 1_000_000
        })

    return rsa_ads


def get_pmax_assets(client: GoogleAdsClient, customer_id: str) -> list:
    """
    Get Performance Max asset group assets including text, image, and video assets.

    Args:
        client: GoogleAdsClient instance
        customer_id: Customer ID (without dashes)

    Returns:
        List of PMAX asset data dictionaries grouped by asset group
    """
    ga_service = client.get_service("GoogleAdsService")

    query = """
        SELECT
            campaign.id,
            campaign.name,
            campaign.status,
            asset_group.id,
            asset_group.name,
            asset_group.status,
            asset_group_asset.asset,
            asset_group_asset.field_type,
            asset_group_asset.status,
            asset.id,
            asset.name,
            asset.type,
            asset.text_asset.text,
            asset.image_asset.full_size.url,
            asset.image_asset.file_size,
            asset.youtube_video_asset.youtube_video_id,
            asset.youtube_video_asset.youtube_video_title
        FROM asset_group_asset
        WHERE campaign.advertising_channel_type = 'PERFORMANCE_MAX'
            AND campaign.status = 'ENABLED'
            AND asset_group.status = 'ENABLED'
            AND asset_group_asset.status = 'ENABLED'
        ORDER BY campaign.name, asset_group.name, asset_group_asset.field_type
    """

    assets = []
    response = ga_service.search(customer_id=customer_id, query=query)

    for row in response:
        asset = row.asset
        asset_data = {
            "campaign_id": row.campaign.id,
            "campaign_name": row.campaign.name,
            "campaign_status": row.campaign.status.name,
            "asset_group_id": row.asset_group.id,
            "asset_group_name": row.asset_group.name,
            "asset_group_status": row.asset_group.status.name,
            "field_type": row.asset_group_asset.field_type.name,
            "asset_status": row.asset_group_asset.status.name,
            "asset_id": asset.id,
            "asset_name": asset.name,
            "asset_type": asset.type_.name,
            "text": asset.text_asset.text if asset.text_asset else None,
            "image_url": asset.image_asset.full_size.url if asset.image_asset and asset.image_asset.full_size else None,
            "image_file_size": asset.image_asset.file_size if asset.image_asset else None,
            "youtube_video_id": asset.youtube_video_asset.youtube_video_id if asset.youtube_video_asset else None,
            "youtube_video_title": asset.youtube_video_asset.youtube_video_title if asset.youtube_video_asset else None,
        }
        assets.append(asset_data)

    return assets


def print_pmax_assets(assets: list) -> None:
    """Pretty print Performance Max asset data grouped by campaign and asset group."""
    print("\n" + "=" * 80)
    print("PERFORMANCE MAX ASSETS")
    print("=" * 80)

    if not assets:
        print("\nNo Performance Max assets found.")
        return

    # Group by campaign, then asset group
    current_campaign = None
    current_asset_group = None

    for asset in assets:
        # Print campaign header when it changes
        if asset["campaign_name"] != current_campaign:
            current_campaign = asset["campaign_name"]
            current_asset_group = None
            print(f"\n{'=' * 70}")
            print(f"Campaign: {current_campaign} (Status: {asset['campaign_status']})")
            print(f"{'=' * 70}")

        # Print asset group header when it changes
        if asset["asset_group_name"] != current_asset_group:
            current_asset_group = asset["asset_group_name"]
            print(f"\n  Asset Group: {current_asset_group} (Status: {asset['asset_group_status']})")
            print(f"  {'-' * 50}")

        # Print asset details based on type
        field_type = asset["field_type"]
        status = asset["asset_status"]

        if asset["text"]:
            print(f"    [{field_type}] ({status}) {asset['text']}")
        elif asset["image_url"]:
            size_kb = asset["image_file_size"] / 1024 if asset["image_file_size"] else 0
            print(f"    [{field_type}] ({status}) Image: {asset['asset_name'] or 'Unnamed'} ({size_kb:.0f} KB)")
            print(f"      URL: {asset['image_url']}")
        elif asset["youtube_video_id"]:
            print(f"    [{field_type}] ({status}) Video: {asset['youtube_video_title'] or 'Unnamed'}")
            print(f"      https://www.youtube.com/watch?v={asset['youtube_video_id']}")
        else:
            print(f"    [{field_type}] ({status}) {asset['asset_type']}: {asset['asset_name'] or 'Unnamed'}")


def get_pmax_listing_groups(client: GoogleAdsClient, customer_id: str) -> list:
    """
    Get Performance Max listing group filters (product targeting/subdivision tree).

    Args:
        client: GoogleAdsClient instance
        customer_id: Customer ID (without dashes)

    Returns:
        List of listing group filter data dictionaries
    """
    ga_service = client.get_service("GoogleAdsService")

    query = """
        SELECT
            campaign.id,
            campaign.name,
            campaign.status,
            asset_group.id,
            asset_group.name,
            asset_group.status,
            asset_group_listing_group_filter.id,
            asset_group_listing_group_filter.type,
            asset_group_listing_group_filter.case_value.product_brand.value,
            asset_group_listing_group_filter.case_value.product_category.category_id,
            asset_group_listing_group_filter.case_value.product_category.level,
            asset_group_listing_group_filter.case_value.product_channel.channel,
            asset_group_listing_group_filter.case_value.product_condition.condition,
            asset_group_listing_group_filter.case_value.product_custom_attribute.value,
            asset_group_listing_group_filter.case_value.product_custom_attribute.index,
            asset_group_listing_group_filter.case_value.product_item_id.value,
            asset_group_listing_group_filter.case_value.product_type.value,
            asset_group_listing_group_filter.case_value.product_type.level,
            asset_group_listing_group_filter.parent_listing_group_filter
        FROM asset_group_listing_group_filter
        WHERE campaign.advertising_channel_type = 'PERFORMANCE_MAX'
            AND campaign.status = 'ENABLED'
            AND asset_group.status = 'ENABLED'
        ORDER BY campaign.name, asset_group.name
    """

    listing_groups = []
    response = ga_service.search(customer_id=customer_id, query=query)

    for row in response:
        lgf = row.asset_group_listing_group_filter
        case_value = lgf.case_value

        # Determine the dimension type and value
        dimension_type = None
        dimension_value = None

        if case_value.product_brand and case_value.product_brand.value:
            dimension_type = "Brand"
            dimension_value = case_value.product_brand.value
        elif case_value.product_category and case_value.product_category.category_id:
            dimension_type = f"Category (L{case_value.product_category.level.name})"
            dimension_value = str(case_value.product_category.category_id)
        elif case_value.product_channel and case_value.product_channel.channel:
            dimension_type = "Channel"
            dimension_value = case_value.product_channel.channel.name
        elif case_value.product_condition and case_value.product_condition.condition:
            dimension_type = "Condition"
            dimension_value = case_value.product_condition.condition.name
        elif case_value.product_custom_attribute and case_value.product_custom_attribute.value:
            dimension_type = f"Custom Attribute {case_value.product_custom_attribute.index.name}"
            dimension_value = case_value.product_custom_attribute.value
        elif case_value.product_item_id and case_value.product_item_id.value:
            dimension_type = "Item ID"
            dimension_value = case_value.product_item_id.value
        elif case_value.product_type and case_value.product_type.value:
            dimension_type = f"Product Type (L{case_value.product_type.level.name})"
            dimension_value = case_value.product_type.value

        listing_groups.append({
            "campaign_id": row.campaign.id,
            "campaign_name": row.campaign.name,
            "campaign_status": row.campaign.status.name,
            "asset_group_id": row.asset_group.id,
            "asset_group_name": row.asset_group.name,
            "asset_group_status": row.asset_group.status.name,
            "filter_id": lgf.id,
            "filter_type": lgf.type_.name,
            "dimension_type": dimension_type,
            "dimension_value": dimension_value,
            "parent_filter": lgf.parent_listing_group_filter if lgf.parent_listing_group_filter else None,
        })

    return listing_groups


def print_pmax_listing_groups(listing_groups: list) -> None:
    """Pretty print Performance Max listing group filters grouped by campaign and asset group."""
    print("\n" + "=" * 80)
    print("PERFORMANCE MAX LISTING GROUPS")
    print("=" * 80)

    if not listing_groups:
        print("\nNo Performance Max listing groups found.")
        return

    current_campaign = None
    current_asset_group = None

    for lg in listing_groups:
        if lg["campaign_name"] != current_campaign:
            current_campaign = lg["campaign_name"]
            current_asset_group = None
            print(f"\n{'=' * 70}")
            print(f"Campaign: {current_campaign} (Status: {lg['campaign_status']})")
            print(f"{'=' * 70}")

        if lg["asset_group_name"] != current_asset_group:
            current_asset_group = lg["asset_group_name"]
            print(f"\n  Asset Group: {current_asset_group} (Status: {lg['asset_group_status']})")
            print(f"  {'-' * 50}")

        filter_type = lg["filter_type"]

        if filter_type == "UNIT_EXCLUDED":
            continue

        if filter_type == "SUBDIVISION":
            if lg["dimension_type"]:
                print(f"    [SUBDIVISION] {lg['dimension_type']}: {lg['dimension_value']}")
            else:
                print(f"    [SUBDIVISION] (Root)")
        elif filter_type == "UNIT_INCLUDED":
            if lg["dimension_type"]:
                print(f"    [INCLUDED] {lg['dimension_type']}: {lg['dimension_value']}")
            else:
                print(f"    [INCLUDED] Everything else")
        else:
            print(f"    [{filter_type}] {lg['dimension_type'] or 'N/A'}: {lg['dimension_value'] or 'N/A'}")


def get_account_summary(client: GoogleAdsClient, customer_id: str, days: int = 30) -> dict:
    """
    Get account-level summary metrics.

    Args:
        client: GoogleAdsClient instance
        customer_id: Customer ID (without dashes)
        days: Number of days to look back for metrics

    Returns:
        Dictionary with account summary
    """
    ga_service = client.get_service("GoogleAdsService")

    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)

    query = f"""
        SELECT
            customer.id,
            customer.descriptive_name,
            customer.currency_code,
            metrics.impressions,
            metrics.clicks,
            metrics.cost_micros,
            metrics.conversions,
            metrics.ctr,
            metrics.average_cpc
        FROM customer
        WHERE segments.date BETWEEN '{start_date.strftime('%Y-%m-%d')}'
            AND '{end_date.strftime('%Y-%m-%d')}'
    """

    response = ga_service.search(customer_id=customer_id, query=query)

    summary = {
        "customer_id": customer_id,
        "name": "",
        "currency": "",
        "impressions": 0,
        "clicks": 0,
        "cost": 0,
        "conversions": 0,
    }

    for row in response:
        summary["name"] = row.customer.descriptive_name
        summary["currency"] = row.customer.currency_code
        summary["impressions"] += row.metrics.impressions
        summary["clicks"] += row.metrics.clicks
        summary["cost"] += row.metrics.cost_micros / 1_000_000
        summary["conversions"] += row.metrics.conversions

    if summary["impressions"] > 0:
        summary["ctr"] = (summary["clicks"] / summary["impressions"]) * 100
    else:
        summary["ctr"] = 0

    if summary["clicks"] > 0:
        summary["avg_cpc"] = summary["cost"] / summary["clicks"]
    else:
        summary["avg_cpc"] = 0

    return summary


def list_accessible_customers(client: GoogleAdsClient) -> list:
    """
    List all customer accounts accessible with current credentials.

    Returns:
        List of customer IDs
    """
    customer_service = client.get_service("CustomerService")
    response = customer_service.list_accessible_customers()

    customer_ids = []
    for resource_name in response.resource_names:
        customer_id = resource_name.split("/")[-1]
        customer_ids.append(customer_id)

    return customer_ids


def get_customer_details(client: GoogleAdsClient, customer_id: str) -> dict:
    """
    Get details about a specific customer account.

    Args:
        client: GoogleAdsClient instance
        customer_id: Customer ID (without dashes)

    Returns:
        Dictionary with customer details
    """
    ga_service = client.get_service("GoogleAdsService")

    query = """
        SELECT
            customer.id,
            customer.descriptive_name,
            customer.currency_code,
            customer.time_zone,
            customer.manager
        FROM customer
        LIMIT 1
    """

    response = ga_service.search(customer_id=customer_id, query=query)

    for row in response:
        return {
            "id": row.customer.id,
            "name": row.customer.descriptive_name,
            "currency": row.customer.currency_code,
            "time_zone": row.customer.time_zone,
            "is_manager": row.customer.manager
        }

    return {}


def print_campaigns(campaigns: list, currency: str = "USD") -> None:
    """Pretty print campaign data."""
    print("\n" + "=" * 80)
    print("CAMPAIGN PERFORMANCE")
    print("=" * 80)

    for campaign in campaigns:
        print(f"\n{campaign['name']}")
        print(f"  Status: {campaign['status']} | Type: {campaign['channel_type']}")
        print(f"  Impressions: {campaign['impressions']:,}")
        print(f"  Clicks: {campaign['clicks']:,} (CTR: {campaign['ctr']:.2f}%)")
        print(f"  Cost: {currency} {campaign['cost']:,.2f}")
        print(f"  Conversions: {campaign['conversions']:.1f}")
        print(f"  Avg CPC: {currency} {campaign['avg_cpc']:.2f}")


def print_ads(ads: list, currency: str = "USD") -> None:
    """Pretty print ad data."""
    print("\n" + "=" * 80)
    print("AD PERFORMANCE (Top 10)")
    print("=" * 80)

    for ad in ads[:10]:
        print(f"\nCampaign: {ad['campaign']} > Ad Group: {ad['ad_group']}")
        print(f"  Type: {ad['ad_type']} | Status: {ad['status']}")
        if ad['headlines']:
            print(f"  Headlines: {', '.join(ad['headlines'][:3])}...")
        if ad['final_urls']:
            print(f"  URL: {ad['final_urls'][0]}")
        print(f"  Impressions: {ad['impressions']:,} | Clicks: {ad['clicks']:,}")
        print(f"  Cost: {currency} {ad['cost']:,.2f} | Conversions: {ad['conversions']:.1f}")


def print_responsive_search_ads(rsa_ads: list, currency: str = "USD") -> None:
    """Pretty print Responsive Search Ad data."""
    print("\n" + "=" * 80)
    print("RESPONSIVE SEARCH ADS")
    print("=" * 80)

    for rsa in rsa_ads:
        print(f"\nCampaign: {rsa['campaign_name']} > Ad Group: {rsa['ad_group_name']}")
        print(f"  Ad ID: {rsa['ad_id']} | Status: {rsa['status']}")
        print(f"  Ad Strength: {rsa['ad_strength']} | Approval: {rsa['approval_status']}")

        if rsa['final_urls']:
            print(f"  URL: {rsa['final_urls'][0]}")
        if rsa['path1'] or rsa['path2']:
            print(f"  Path: /{rsa['path1'] or ''}/{rsa['path2'] or ''}")

        print(f"  Headlines ({len(rsa['headlines'])}):")
        for i, h in enumerate(rsa['headlines'], 1):
            pin_info = f" [Pinned: {h['pinned_field']}]" if h['pinned_field'] and h['pinned_field'] != 'UNSPECIFIED' else ""
            print(f"    {i}. {h['text']}{pin_info}")

        print(f"  Descriptions ({len(rsa['descriptions'])}):")
        for i, d in enumerate(rsa['descriptions'], 1):
            pin_info = f" [Pinned: {d['pinned_field']}]" if d['pinned_field'] and d['pinned_field'] != 'UNSPECIFIED' else ""
            print(f"    {i}. {d['text']}{pin_info}")

        print(f"  Performance:")
        print(f"    Impressions: {rsa['impressions']:,} | Clicks: {rsa['clicks']:,} (CTR: {rsa['ctr']:.2f}%)")
        print(f"    Cost: {currency} {rsa['cost']:,.2f} | Avg CPC: {currency} {rsa['avg_cpc']:.2f}")
        print(f"    Conversions: {rsa['conversions']:.1f}")
        print("-" * 60)


def export_rsa_to_txt(rsa_ads: list, base_path: str = "rsa_headlines_descriptions",
                      days: int = 30) -> list:
    """
    Export RSA headlines and descriptions to three text files, one per status:
    ENABLED, PAUSED, and REMOVED.

    Each ad gets a header block with campaign name, ad group name, ad ID,
    ad strength, and date range, followed by all headlines listed out,
    then all descriptions listed out.

    Args:
        rsa_ads: List of RSA data dictionaries from get_responsive_search_ads()
        base_path: Base path/name for output files (without extension).
                   Files will be named <base_path>_enabled.txt, etc.
        days: Number of days used in the query (for date range display)

    Returns:
        List of paths to the created text files
    """
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    date_range = f"{start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}"

    statuses = ["ENABLED", "PAUSED", "REMOVED"]
    created_files = []

    for status in statuses:
        filtered = [rsa for rsa in rsa_ads if rsa["status"] == status]
        output_path = f"{base_path}_{status.lower()}.txt"

        with open(output_path, "w", encoding="utf-8") as f:
            if not filtered:
                f.write(f"No {status} Responsive Search Ads found.\n")
            else:
                for rsa in filtered:
                    f.write(f"Campaign: {rsa['campaign_name']}\n")
                    f.write(f"Ad Group: {rsa['ad_group_name']}\n")
                    f.write(f"Ad ID: {rsa['ad_id']}\n")
                    f.write(f"Ad Strength: {rsa['ad_strength']}\n")
                    f.write(f"Date Range: {date_range}\n")
                    f.write(f"Status: {status}\n")
                    f.write("\n")

                    f.write("Headlines:\n")
                    for i, h in enumerate(rsa["headlines"], 1):
                        f.write(f"  {i}. {h['text']}\n")

                    f.write("\n")

                    f.write("Descriptions:\n")
                    for i, d in enumerate(rsa["descriptions"], 1):
                        f.write(f"  {i}. {d['text']}\n")

                    f.write("\n" + "-" * 60 + "\n\n")

        full_path = os.path.abspath(output_path)
        created_files.append(full_path)
        print(f"  {status}: {len(filtered)} ad(s) -> {full_path}")

    return created_files


def export_pmax_assets_to_txt(assets: list, output_path: str = "pmax_assets.txt") -> str:
    """
    Export Performance Max assets to a text file.

    Args:
        assets: List of PMAX asset data dictionaries from get_pmax_assets()
        output_path: Path for the output text file

    Returns:
        The path to the created text file
    """
    with open(output_path, "w", encoding="utf-8") as f:
        if not assets:
            f.write("No Performance Max assets found.\n")
        else:
            current_campaign = None
            current_asset_group = None

            for asset in assets:
                if asset["campaign_name"] != current_campaign:
                    current_campaign = asset["campaign_name"]
                    current_asset_group = None
                    f.write(f"\n{'=' * 70}\n")
                    f.write(f"Campaign: {current_campaign} (Status: {asset['campaign_status']})\n")
                    f.write(f"{'=' * 70}\n")

                if asset["asset_group_name"] != current_asset_group:
                    current_asset_group = asset["asset_group_name"]
                    f.write(f"\n  Asset Group: {current_asset_group} (Status: {asset['asset_group_status']})\n")
                    f.write(f"  {'-' * 50}\n")

                field_type = asset["field_type"]
                status = asset["asset_status"]

                if asset["text"]:
                    f.write(f"    [{field_type}] ({status}) {asset['text']}\n")
                elif asset["image_url"]:
                    size_kb = asset["image_file_size"] / 1024 if asset["image_file_size"] else 0
                    f.write(f"    [{field_type}] ({status}) Image: {asset['asset_name'] or 'Unnamed'} ({size_kb:.0f} KB)\n")
                    f.write(f"      URL: {asset['image_url']}\n")
                elif asset["youtube_video_id"]:
                    f.write(f"    [{field_type}] ({status}) Video: {asset['youtube_video_title'] or 'Unnamed'}\n")
                    f.write(f"      https://www.youtube.com/watch?v={asset['youtube_video_id']}\n")
                else:
                    f.write(f"    [{field_type}] ({status}) {asset['asset_type']}: {asset['asset_name'] or 'Unnamed'}\n")

    full_path = os.path.abspath(output_path)
    print(f"\nPMAX assets exported to: {full_path}")
    return full_path


def export_pmax_listing_groups_to_txt(listing_groups: list, output_path: str = "pmax_listing_groups.txt") -> str:
    """
    Export Performance Max listing group filters to a text file.

    Args:
        listing_groups: List of listing group data dictionaries from get_pmax_listing_groups()
        output_path: Path for the output text file

    Returns:
        The path to the created text file
    """
    with open(output_path, "w", encoding="utf-8") as f:
        if not listing_groups:
            f.write("No Performance Max listing groups found.\n")
        else:
            current_campaign = None
            current_asset_group = None

            for lg in listing_groups:
                if lg["campaign_name"] != current_campaign:
                    current_campaign = lg["campaign_name"]
                    current_asset_group = None
                    f.write(f"\n{'=' * 70}\n")
                    f.write(f"Campaign: {current_campaign} (Status: {lg['campaign_status']})\n")
                    f.write(f"{'=' * 70}\n")

                if lg["asset_group_name"] != current_asset_group:
                    current_asset_group = lg["asset_group_name"]
                    f.write(f"\n  Asset Group: {current_asset_group} (Status: {lg['asset_group_status']})\n")
                    f.write(f"  {'-' * 50}\n")

                filter_type = lg["filter_type"]

                if filter_type == "UNIT_EXCLUDED":
                    continue

                if filter_type == "SUBDIVISION":
                    if lg["dimension_type"]:
                        f.write(f"    [SUBDIVISION] {lg['dimension_type']}: {lg['dimension_value']}\n")
                    else:
                        f.write(f"    [SUBDIVISION] (Root)\n")
                elif filter_type == "UNIT_INCLUDED":
                    if lg["dimension_type"]:
                        f.write(f"    [INCLUDED] {lg['dimension_type']}: {lg['dimension_value']}\n")
                    else:
                        f.write(f"    [INCLUDED] Everything else\n")
                else:
                    f.write(f"    [{filter_type}] {lg['dimension_type'] or 'N/A'}: {lg['dimension_value'] or 'N/A'}\n")

    full_path = os.path.abspath(output_path)
    print(f"\nPMAX listing groups exported to: {full_path}")
    return full_path


def print_summary(summary: dict) -> None:
    """Pretty print account summary."""
    currency = summary.get('currency', 'USD')

    print("\n" + "=" * 80)
    print(f"ACCOUNT SUMMARY: {summary['name']}")
    print("=" * 80)
    print(f"  Customer ID: {summary['customer_id']}")
    print(f"  Total Impressions: {summary['impressions']:,}")
    print(f"  Total Clicks: {summary['clicks']:,}")
    print(f"  CTR: {summary['ctr']:.2f}%")
    print(f"  Total Cost: {currency} {summary['cost']:,.2f}")
    print(f"  Avg CPC: {currency} {summary['avg_cpc']:.2f}")
    print(f"  Total Conversions: {summary['conversions']:.1f}")


def query_customer(client: GoogleAdsClient, customer_id: str, days: int = 30,
                   show_ads: bool = False, show_rsa: bool = False,
                   show_pmax: bool = False, show_listing_groups: bool = False) -> dict:
    """
    Query all data for a specific customer.

    Args:
        client: GoogleAdsClient instance
        customer_id: Customer ID (without dashes)
        days: Number of days to look back
        show_ads: Whether to also fetch individual ad data
        show_rsa: Whether to also fetch Responsive Search Ad data
        show_pmax: Whether to also fetch Performance Max asset data
        show_listing_groups: Whether to also fetch PMAX listing group filters

    Returns:
        Dictionary with all queried data
    """
    customer_id = customer_id.replace("-", "")

    result = {
        "summary": get_account_summary(client, customer_id, days),
        "campaigns": get_campaigns(client, customer_id, days),
    }

    if show_ads:
        result["ads"] = get_ads(client, customer_id, days)

    if show_rsa:
        result["responsive_search_ads"] = get_responsive_search_ads(client, customer_id, days)

    if show_pmax:
        result["pmax_assets"] = get_pmax_assets(client, customer_id)

    if show_listing_groups:
        result["pmax_listing_groups"] = get_pmax_listing_groups(client, customer_id)

    return result


def main():
    print("=" * 60)
    print("Google Ads Query Tool")
    print("=" * 60)

    try:
        client = load_client()
        print("\nSuccessfully loaded Google Ads client")
    except Exception as e:
        print(f"\nFailed to load client: {e}")
        print("\nMake sure you have a valid google-ads.yaml file.")
        print("Run google_ads_auth.py first to generate credentials.")
        return

    try:
        customer_ids = list_accessible_customers(client)
        print(f"\nFound {len(customer_ids)} accessible customer account(s)")

        if not customer_ids:
            print("\nNo accessible customer accounts found.")
            return

        print("\nAccessible Customer Accounts:")
        print("-" * 40)

        for cid in customer_ids:
            try:
                details = get_customer_details(client, cid)
                account_type = "Manager" if details.get('is_manager') else "Client"
                print(f"  {cid} - {details.get('name', 'Unknown')} ({account_type})")
            except GoogleAdsException:
                print(f"  {cid} - (Unable to access details)")

    except GoogleAdsException as e:
        print(f"\nError listing customers: {e}")
        return

    print()
    customer_id = input("Enter Customer ID to query (without dashes): ").strip()

    if not customer_id:
        print("No customer ID provided. Exiting.")
        return

    customer_id = customer_id.replace("-", "")

    days_input = input("Enter number of days to look back (default 30): ").strip()
    days = int(days_input) if days_input else 30

    print(f"\nQuerying data for customer {customer_id} (last {days} days)...")

    try:
        summary = get_account_summary(client, customer_id, days)
        print_summary(summary)

        campaigns = get_campaigns(client, customer_id, days)
        if campaigns:
            print_campaigns(campaigns, summary.get('currency', 'USD'))
        else:
            print("\nNo campaigns found.")

        print()
        show_ads = input("Show individual ad performance? (y/n): ").strip().lower()

        if show_ads == 'y':
            ads = get_ads(client, customer_id, days)
            if ads:
                print_ads(ads, summary.get('currency', 'USD'))
            else:
                print("\nNo ads found.")

        print()
        show_rsa = input("Show Responsive Search Ad details? (y/n): ").strip().lower()

        if show_rsa == 'y':
            rsa_ads = get_responsive_search_ads(client, customer_id, days)
            if rsa_ads:
                print_responsive_search_ads(rsa_ads, summary.get('currency', 'USD'))
                print(f"\nTotal RSAs found: {len(rsa_ads)}")

                print()
                export_txt = input("Export headlines/descriptions to text files? (y/n): ").strip().lower()
                if export_txt == 'y':
                    base_name = input("Enter base filename (default: rsa_headlines_descriptions): ").strip()
                    if not base_name:
                        base_name = "rsa_headlines_descriptions"
                    print("\nExporting 3 files by status...")
                    export_rsa_to_txt(rsa_ads, base_name, days)
            else:
                print("\nNo Responsive Search Ads found.")

        print()
        show_pmax = input("Show Performance Max assets? (y/n): ").strip().lower()

        if show_pmax == 'y':
            pmax_assets = get_pmax_assets(client, customer_id)
            print_pmax_assets(pmax_assets)
            if pmax_assets:
                print(f"\nTotal PMAX assets found: {len(pmax_assets)}")
                pmax_path = input("Enter filename for PMAX assets (default: pmax_assets.txt): ").strip()
                if not pmax_path:
                    pmax_path = "pmax_assets.txt"
                export_pmax_assets_to_txt(pmax_assets, pmax_path)

            print()
            show_listing = input("Show Performance Max listing groups? (y/n): ").strip().lower()

            if show_listing == 'y':
                listing_groups = get_pmax_listing_groups(client, customer_id)
                print_pmax_listing_groups(listing_groups)
                if listing_groups:
                    print(f"\nTotal listing group filters found: {len(listing_groups)}")
                    lg_path = input("Enter filename for listing groups (default: pmax_listing_groups.txt): ").strip()
                    if not lg_path:
                        lg_path = "pmax_listing_groups.txt"
                    export_pmax_listing_groups_to_txt(listing_groups, lg_path)

    except GoogleAdsException as ex:
        print(f"\nGoogle Ads API Error:")
        for error in ex.failure.errors:
            print(f"  - {error.message}")
            if error.location:
                for field in error.location.field_path_elements:
                    print(f"    Field: {field.field_name}")
    except Exception as e:
        print(f"\nError: {e}")


if __name__ == "__main__":
    main()
