import os
from notion_client import Client

# Set these environment variables before running
NOTION_TOKEN = os.environ.get("NOTION_TOKEN")
DATABASE_ID = os.environ.get("NOTION_DATABASE_ID", "c94ae236-8a76-4d4f-b976-3cbd777d885d")

if not NOTION_TOKEN:
    raise ValueError("NOTION_TOKEN environment variable is required")

# Initialize Notion client
notion = Client(auth=NOTION_TOKEN)

# Example: Read pages from a Notion database
def read_database():
    response = notion.databases.query(database_id=DATABASE_ID)
    for result in response["results"]:
        title = result["properties"]["BLI NOTION WORKSPACE"]["title"]
        if title:
            print("📝 Page Title:", title[0]["plain_text"])
        else:
            print("🔹 Untitled Page")

# Example: Add a new page to the database
def create_page(name):
    new_page = notion.pages.create(
        parent={"database_id": DATABASE_ID},
        properties={
            "Name": {
                "title": [
                    {
                        "text": {
                            "content": name
                        }
                    }
                ]
            }
        }
    )
    print(f"✅ Created page: {name}")

# Main routine
if __name__ == "__main__":
    read_database()
    create_page("New Task from Python")
