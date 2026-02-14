"""
Google Ads OAuth 2.0 Authentication Script

This script helps you generate a refresh token for the Google Ads API.

Prerequisites:
1. Enable Google Ads API in Google Cloud Console
2. Create OAuth 2.0 credentials (Desktop app type)
3. Have your Client ID and Client Secret ready

Usage:
    python google_ads_auth.py
"""

try:
    from google_auth_oauthlib.flow import InstalledAppFlow
except ImportError:
    import sys
    import subprocess
    print("google-auth-oauthlib not found. Attempting to install...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "google-auth-oauthlib"])
    from google_auth_oauthlib.flow import InstalledAppFlow

# Google Ads API scope
SCOPES = ["https://www.googleapis.com/auth/adwords"]

def get_refresh_token(client_id: str, client_secret: str) -> str:
    """
    Runs OAuth flow and returns a refresh token.

    Args:
        client_id: Your OAuth 2.0 Client ID
        client_secret: Your OAuth 2.0 Client Secret

    Returns:
        The refresh token string
    """
    # Create the OAuth flow configuration
    client_config = {
        "installed": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": ["http://localhost"]
        }
    }

    # Run the OAuth flow
    flow = InstalledAppFlow.from_client_config(client_config, scopes=SCOPES)

    # This will open a browser window for authentication
    credentials = flow.run_local_server(port=8080)

    return credentials.refresh_token


def main():
    print("=" * 60)
    print("Google Ads API - OAuth 2.0 Refresh Token Generator")
    print("=" * 60)
    print()

    # Get credentials from user
    client_id = input("Enter your Client ID: ").strip()
    client_secret = input("Enter your Client Secret: ").strip()

    if not client_id or not client_secret:
        print("Error: Client ID and Client Secret are required.")
        return

    print()
    print("Opening browser for Google authentication...")
    print("Please sign in with the Google account that has access to your Google Ads.")
    print()

    try:
        refresh_token = get_refresh_token(client_id, client_secret)

        print()
        print("=" * 60)
        print("SUCCESS! Here's your refresh token:")
        print("=" * 60)
        print()
        print(refresh_token)
        print()
        print("=" * 60)
        print()
        print("Now create a 'google-ads.yaml' file with the following content:")
        print()
        print(f"""developer_token: "YOUR_DEVELOPER_TOKEN"
client_id: "{client_id}"
client_secret: "{client_secret}"
refresh_token: "{refresh_token}"
login_customer_id: "YOUR_LOGIN_CUSTOMER_ID"
""")
        print()
        print("Replace YOUR_DEVELOPER_TOKEN and YOUR_LOGIN_CUSTOMER_ID with your values.")
        print("(login_customer_id should be your MCC account ID without dashes)")

    except Exception as e:
        print(f"Error during authentication: {e}")
        print()
        print("Troubleshooting tips:")
        print("1. Make sure you've enabled Google Ads API in Cloud Console")
        print("2. Verify your Client ID and Client Secret are correct")
        print("3. Ensure you're signing in with an account that has Google Ads access")


if __name__ == "__main__":
    main()
