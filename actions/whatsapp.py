import httpx
import json
import os

# Resolve the directory containing this file.
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Load your contacts
with open(os.path.join(BASE_DIR, "contacts.json")) as f:
    CONTACTS = json.load(f)  # e.g. {"Shubham": "919876543210"}

async def send_whatsapp(contact_name: str, message: str):
    phone = CONTACTS.get(contact_name)
    if not phone:
        return {"error": f"Contact '{contact_name}' not found"}
    
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "http://localhost:3001/send",
            json={"phone": phone, "message": message},
            timeout=30
        )
    return resp.json()