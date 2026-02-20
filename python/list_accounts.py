#!/usr/bin/env python3
"""List all accessible client accounts under the manager account."""

from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException

CONFIG  = "google-ads.yaml"
MGR_ID  = "9839505808"

def main():
    client = GoogleAdsClient.load_from_storage(CONFIG)

    # List via CustomerService
    cust_svc = client.get_service("CustomerService")
    resp = cust_svc.list_accessible_customers()
    print("Accessible resource names:")
    for rn in resp.resource_names:
        print(f"  {rn}")

    # Query child accounts under manager
    print("\nChild accounts via GoogleAdsService:")
    ga_svc = client.get_service("GoogleAdsService")
    query = """
        SELECT
            customer_client.id,
            customer_client.descriptive_name,
            customer_client.manager,
            customer_client.status,
            customer_client.currency_code,
            customer_client.level
        FROM customer_client
        WHERE customer_client.status = 'ENABLED'
        ORDER BY customer_client.level, customer_client.id
    """
    try:
        rows = ga_svc.search(customer_id=MGR_ID, query=query)
        for row in rows:
            cc = row.customer_client
            kind = "MGR" if cc.manager else "CLIENT"
            print(f"  [{kind}] id={cc.id}  level={cc.level}  name={cc.descriptive_name!r}  currency={cc.currency_code}")
    except GoogleAdsException as ex:
        for e in ex.failure.errors:
            print(f"  API error: {e.message}")

if __name__ == "__main__":
    main()
