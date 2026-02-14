import os
from notion_client import Client
import json

# Set NOTION_TOKEN environment variable before running
NOTION_TOKEN = os.environ.get("NOTION_TOKEN")
if not NOTION_TOKEN:
    raise ValueError("NOTION_TOKEN environment variable is required")

notion = Client(auth=NOTION_TOKEN)

def list_accessible_items():
    print("🔍 Listing accessible Notion pages and databases...\n")
    response = notion.search()  # no filter

    for result in response["results"]:
        obj_type = result["object"]
        title = "Untitled"

        # Pages
        if obj_type == "page":
            props = result.get("properties", {})
            title_prop = props.get("Name", {}).get("title", [])
            if title_prop:
                title = title_prop[0]["plain_text"]

        # Databases
        elif obj_type == "database":
            title_list = result.get("title", [])
            if title_list:
                title = title_list[0]["plain_text"]

        print(f"🗂 {obj_type.capitalize()} | ID: {result['id']} | Title: {title}")

if __name__ == "__main__":
    list_accessible_items()
