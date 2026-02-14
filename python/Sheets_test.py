import gspread
from google.oauth2.service_account import Credentials

creds = Credentials.from_service_account_file("sb-3-317917-627351a65078.json", scopes=[
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
])
client = gspread.authorize(creds)

sheet = client.open("Google Ads Data").sheet1
sheet.update_cell(1, 1, "It works!")
