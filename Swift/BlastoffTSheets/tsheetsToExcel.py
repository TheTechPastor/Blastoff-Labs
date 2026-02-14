import requests
import pandas as pd

# 🔐 TODO: Store token securely (e.g., environment variable or config file)
TSHEETS_TOKEN = "S.17__36245ab8737de7858c5547b43052f779b3873d43"

# 📡 API setup
url = "https://rest.tsheets.com/api/v1/timesheets"
querystring = {
    "start_date": "2025-07-01",
    "end_date": "2025-07-20",  # optional but recommended for performance
}

headers = {
    "Authorization": f"Bearer {TSHEETS_TOKEN}",
}

# 🔽 Get the data
response = requests.get(url, headers=headers, params=querystring)
data = response.json()



# ✅ Extract timesheet data (adjust depending on actual structure)
timesheets = data.get("results", {}).get("timesheets", {})

# 📊 Convert to DataFrame
df = pd.DataFrame(timesheets.values())  # values() because keys are timesheet IDs

# 🧹 Optional: Clean and reorder columns
columns_to_keep = [
    "id", "user_id", "jobcode_id", "start", "end", "duration", "notes", "date",
]
df = df[columns_to_keep] if set(columns_to_keep).issubset(df.columns) else df

# 📤 Save to Excel
df.to_excel("tsheets_timesheets.xlsx", index=False)
print("✅ Data written to tsheets_timesheets.xlt 🤫🤫")


