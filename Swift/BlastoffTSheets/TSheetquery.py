# ---
# title: Python program to talk to and query TSheets
# description: blastoff labs 
# https://github.com/TSheetsTeam/api_python
# grabs timesheet information in json format
# ---

import requests

url = "https://rest.tsheets.com/api/v1/timesheets"


querystring = {
        
        "start_date":"2025-07-01",
        }

payload = ""
headers = {
        'Authorization': "Bearer S.17__36245ab8737de7858c5547b43052f779b3873d43",  #  <----- Token whiuch TSHeets says to not hard code.  perhapos i will put it in a variable later   TODO: create a variable to hold the token
  }

response = requests.request("GET", url, data=payload, headers=headers, params=querystring)

# print(response.text)

data = response.json() # Automatically parses JSON from response

jobcodes = data['supplemental_data']['jobcodes']
for job_id, job in jobcodes.items():
    print(f"{job_id}: {job['name']}")

def find_user_by_name(users, name):
    return next((user for user in users.values() if user['display_name'] == name), None)

user = find_user_by_name(data['supplemental_data']['users'], "Steve Bell (1)")
print(user['email'] if user else "Not found")
