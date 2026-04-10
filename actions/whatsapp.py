import os
import httpx
from dotenv import load_dotenv

load_dotenv()

PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN")
API_VERSION = os.getenv("WHATSAPP_API_VERSION", "v19.0")

BASE_URL = f"https://graph.facebook.com/{API_VERSION}/{PHONE_NUMBER_ID}/messages"


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }


async def send_whatsapp_message(to: str, message: str) -> dict:
    """
    Send a text message via WhatsApp Business Cloud API.

    Args:
        to: Recipient phone number in E.164 format (e.g. "919876543210")
        message: Plain text message body

    Returns:
        API response dict with message id on success, or error detail.
    """
    if not PHONE_NUMBER_ID or not ACCESS_TOKEN:
        return {"success": False, "error": "WhatsApp credentials not configured in .env"}

    # Strip leading + if present — Meta API expects digits only
    to = to.lstrip("+")

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to,
        "type": "text",
        "text": {"preview_url": False, "body": message},
    }

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.post(BASE_URL, headers=_headers(), json=payload)

    data = response.json()

    if response.status_code == 200 and "messages" in data:
        return {"success": True, "message_id": data["messages"][0]["id"]}

    error = data.get("error", {})
    return {
        "success": False,
        "error": error.get("message", "Unknown error"),
        "code": error.get("code"),
    }
