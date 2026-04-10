import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()

GMAIL_USER = os.getenv("GMAIL_USER")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587


def send_email(to: str, subject: str, body: str) -> dict:
    """
    Send an email via Gmail SMTP using an App Password.

    Args:
        to:      Recipient email address
        subject: Email subject line
        body:    Plain-text email body

    Returns:
        {"success": True} or {"success": False, "error": "..."}
    """
    if not GMAIL_USER or not GMAIL_APP_PASSWORD:
        return {"success": False, "error": "Gmail credentials not configured in .env"}

    msg = MIMEMultipart()
    msg["From"] = GMAIL_USER
    msg["To"] = to
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.login(GMAIL_USER, GMAIL_APP_PASSWORD)
            server.sendmail(GMAIL_USER, to, msg.as_string())
        return {"success": True}
    except smtplib.SMTPAuthenticationError:
        return {"success": False, "error": "Gmail authentication failed — check GMAIL_USER and GMAIL_APP_PASSWORD"}
    except smtplib.SMTPRecipientsRefused:
        return {"success": False, "error": f"Recipient address rejected: {to}"}
    except Exception as e:
        return {"success": False, "error": str(e)}
