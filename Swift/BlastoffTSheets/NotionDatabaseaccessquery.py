import os
from notion_client import Client

# Set NOTION_TOKEN environment variable before running
NOTION_TOKEN = os.environ.get("NOTION_TOKEN")
if not NOTION_TOKEN:
    raise ValueError("NOTION_TOKEN environment variable is required")
notion = Client(auth=NOTION_TOKEN)

def list_accessible_databases():
    print("🔍 Listing accessible Notion databases...\n")
    response = notion.search(filter={"property": "object", "value": "database"})

    if not response["results"]:
        print("⚠️ No databases found. Make sure your integration has access.")
        return

    for db in response["results"]:
        title = "Untitled"
        title_list = db.get("title", [])
        if title_list:
            title = title_list[0].get("plain_text", "Untitled")

        print(f"🗂 Database | ID: {db['id']} | Title: {title}")


if __name__ == "__main__":
    list_accessible_databases()
