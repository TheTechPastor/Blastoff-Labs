import requests

# Setup
url = "https://rest.tsheets.com/api/v1/timesheets"
headers = {
    "Authorization": "Bearer S.17__36245ab8737de7858c5547b43052f779b3873d43",
}
params = {
    "start_date": "2025-07-01",
}

# Fetch data
response = requests.get(url, headers=headers, params=params)
data = response.json()

# 🔍 Recursive function to find all keys
def extract_keys(obj, prefix=''):
    keys = set()
    if isinstance(obj, dict):
        for k, v in obj.items():
            full_key = f"{prefix}.{k}" if prefix else k
            keys.add(full_key)
            keys.update(extract_keys(v, prefix=full_key))
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            keys.update(extract_keys(item, prefix=prefix + f"[{i}]"))
    return keys

# 🎯 Target the timesheets data (adjust as needed)
timesheets = data.get("results", {}).get("timesheets", {})
flattened_keys = set()

for ts_id, timesheet in timesheets.items():
    flattened_keys.update(extract_keys(timesheet))

# 🖨️ Print results
print("\n".join(sorted(flattened_keys)))
