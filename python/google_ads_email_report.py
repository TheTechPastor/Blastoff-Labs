"""
Google Ads Daily Email Report

Generates Google Ads report files (RSA, PMAX assets, PMAX listing groups)
and emails them as attachments via Gmail SMTP.

Prerequisites:
1. google_ads_query.py must be in the same directory
2. A valid google-ads.yaml configuration file
3. A Gmail account with 2-Factor Authentication enabled
4. A Gmail App Password (NOT your regular Gmail password)

Gmail App Password Setup:
1. Go to https://myaccount.google.com/security
2. Enable 2-Step Verification if not already enabled
3. Go to https://myaccount.google.com/apppasswords
4. Select "Mail" and your device, then click "Generate"
5. Copy the 16-character App Password and paste it below

Cron Job Setup (run daily at 8:00 AM):
    crontab -e
    0 8 * * * /usr/bin/python3 /Users/michael/Documents/GitHub/MyProjects/Python/google_ads_email_report.py

Usage:
    python google_ads_email_report.py              # Run report and send email
    python google_ads_email_report.py --setup-cron # Show cron setup instructions
"""
# TODO: Steve has updates on the format of the txt files i am sending out.  I do not quite understand what he wants do i cannot code it.

# TODO: I am now using back into github and using tower as my Git manager 

import os
import sys
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime

# Add script directory to path so we can import google_ads_query
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from google_ads_query import (
    load_client,
    get_responsive_search_ads,
    get_pmax_assets,
    get_pmax_listing_groups,
    export_rsa_to_txt,
    export_pmax_assets_to_txt,
    export_pmax_listing_groups_to_txt,
)

# ============================================================
# CONFIGURATION - Update these values
# ============================================================

SENDER_EMAIL = "michael@blastofflabs.com"
SENDER_APP_PASSWORD = "gsrk bawm cvdb wfji"  # Gmail App Password (16 chars)
RECIPIENT_EMAIL = "steve@blastofflabs.com"
CUSTOMER_ID = "9255741452"  # Google Ads Customer ID (no dashes)
DAYS = 30  # Lookback period for metrics
OUTPUT_DIR = SCRIPT_DIR  # Directory for generated report files

# ============================================================


def generate_reports(customer_id: str, days: int = 30, output_dir: str = ".") -> list:
    """
    Generate all report files non-interactively.

    Args:
        customer_id: Google Ads customer ID (without dashes)
        days: Number of days to look back for metrics
        output_dir: Directory to save report files

    Returns:
        List of file paths for all generated reports
    """
    print(f"[{datetime.now()}] Loading Google Ads client...")
    client = load_client(os.path.join(SCRIPT_DIR, "google-ads.yaml"))

    customer_id = customer_id.replace("-", "")
    all_files = []

    # RSA Reports (3 files: enabled, paused, removed)
    print(f"[{datetime.now()}] Querying Responsive Search Ads...")
    rsa_ads = get_responsive_search_ads(client, customer_id, days)
    print(f"  Found {len(rsa_ads)} RSA(s)")

    base_path = os.path.join(output_dir, "rsa_headlines_descriptions")
    rsa_files = export_rsa_to_txt(rsa_ads, base_path, days)
    all_files.extend(rsa_files)

    # PMAX Assets Report (1 file)
    print(f"[{datetime.now()}] Querying Performance Max assets...")
    pmax_assets = get_pmax_assets(client, customer_id)
    print(f"  Found {len(pmax_assets)} PMAX asset(s)")

    pmax_path = os.path.join(output_dir, "pmax_assets.txt")
    export_pmax_assets_to_txt(pmax_assets, pmax_path)
    all_files.append(os.path.abspath(pmax_path))

    # PMAX Listing Groups Report (1 file)
    print(f"[{datetime.now()}] Querying Performance Max listing groups...")
    listing_groups = get_pmax_listing_groups(client, customer_id)
    print(f"  Found {len(listing_groups)} listing group filter(s)")

    lg_path = os.path.join(output_dir, "pmax_listing_groups.txt")
    export_pmax_listing_groups_to_txt(listing_groups, lg_path)
    all_files.append(os.path.abspath(lg_path))

    return all_files


def send_email(sender: str, password: str, recipient: str, files: list) -> None:
    """
    Send an email with report files as attachments via Gmail SMTP.

    Args:
        sender: Gmail address of the sender
        password: Gmail App Password
        recipient: Email address of the recipient
        files: List of file paths to attach
    """
    today = datetime.now().strftime("%Y-%m-%d")

    msg = MIMEMultipart()
    msg["From"] = sender
    msg["To"] = recipient
    msg["Subject"] = f"Google Ads Report - {today}"

    body = (
        f"Google Ads Daily Report\n"
        f"Date: {today}\n"
        f"Customer ID: {CUSTOMER_ID}\n"
        f"Lookback: {DAYS} days\n\n"
        f"Attached files:\n"
    )
    for f in files:
        body += f"  - {os.path.basename(f)}\n"

    body += (
        f"\n\n-- \n"
        f"Michael Wilson\n"
        f"Tech Pastor\n"
        f"Blastoff Labs\n"
        f"360-775-8494\n"
        f"michael@blastofflabs.com\n"
        f"https://techpastorsolutions.com\n\n"
        f"I have the full expectation of privacy with this email. Only the intended recipient(s) may read, use and respond to this email. My 4th amendment rights are secure.\n"
    )

    msg.attach(MIMEText(body, "plain"))

    # Attach each file
    for file_path in files:
        if not os.path.exists(file_path):
            print(f"  Warning: File not found, skipping: {file_path}")
            continue

        with open(file_path, "rb") as attachment:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(attachment.read())

        encoders.encode_base64(part)
        part.add_header(
            "Content-Disposition",
            f"attachment; filename={os.path.basename(file_path)}"
        )
        msg.attach(part)

    print(f"[{datetime.now()}] Connecting to Gmail SMTP...")
    with smtplib.SMTP("smtp.gmail.com", 587) as server:
        server.starttls()
        server.login(sender, password)
        server.send_message(msg)

    print(f"[{datetime.now()}] Email sent to {recipient}")


def show_cron_setup():
    """Print instructions for setting up a cron job."""
    script_path = os.path.abspath(__file__)
    python_path = sys.executable

    print("\n" + "=" * 60)
    print("CRON JOB SETUP")
    print("=" * 60)
    print("\n1. Open your crontab for editing:")
    print("   crontab -e\n")
    print("2. Add one of the following lines:\n")
    print("   Daily at 8:00 AM:")
    print(f"   0 8 * * * {python_path} {script_path}\n")
    print("   Daily at 6:00 AM:")
    print(f"   0 6 * * * {python_path} {script_path}\n")
    print("   Every weekday at 9:00 AM:")
    print(f"   0 9 * * 1-5 {python_path} {script_path}\n")
    print("3. Save and exit the editor.\n")
    print("4. Verify cron is set:")
    print("   crontab -l\n")
    print("Note: Make sure the configuration variables at the top of")
    print(f"  {script_path}")
    print("  are filled in before scheduling.\n")


def main():
    # Handle --setup-cron flag
    if len(sys.argv) > 1 and sys.argv[1] == "--setup-cron":
        show_cron_setup()
        return

    print("=" * 60)
    print("Google Ads Daily Email Report")
    print("=" * 60)

    # Validate configuration
    if SENDER_EMAIL == "your_email@gmail.com":
        print("\nError: Please update the configuration variables at the top of this script.")
        print("  SENDER_EMAIL, SENDER_APP_PASSWORD, RECIPIENT_EMAIL, CUSTOMER_ID")
        return

    try:
        # Generate all report files
        report_files = generate_reports(CUSTOMER_ID, DAYS, OUTPUT_DIR)

        if not report_files:
            print(f"\n[{datetime.now()}] No report files were generated.")
            return

        print(f"\n[{datetime.now()}] Generated {len(report_files)} report file(s)")

        # Send email with attachments
        send_email(SENDER_EMAIL, SENDER_APP_PASSWORD, RECIPIENT_EMAIL, report_files)

        print(f"\n[{datetime.now()}] Report complete.")

    except Exception as e:
        print(f"\n[{datetime.now()}] Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
