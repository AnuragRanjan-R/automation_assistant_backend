from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from actions.whatsapp import send_whatsapp_message
from actions.email import send_email

app = FastAPI(title="Personal Automation Bot")

# Allow the Next.js frontend on localhost:3000
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request / Response models ─────────────────────────────────────────────────

class WhatsAppRequest(BaseModel):
    to: str          # E.164 phone number, e.g. "919876543210"
    message: str


class WhatsAppResponse(BaseModel):
    success: bool
    message_id: str | None = None
    error: str | None = None


class EmailRequest(BaseModel):
    to: str       # recipient email address
    subject: str
    body: str


class EmailResponse(BaseModel):
    success: bool
    error: str | None = None


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/whatsapp/send", response_model=WhatsAppResponse)
async def whatsapp_send(req: WhatsAppRequest):
    if not req.to or not req.message:
        raise HTTPException(status_code=400, detail="'to' and 'message' are required")

    result = await send_whatsapp_message(to=req.to, message=req.message)
    return result


@app.post("/email/send", response_model=EmailResponse)
def email_send(req: EmailRequest):
    if not req.to or not req.subject or not req.body:
        raise HTTPException(status_code=400, detail="'to', 'subject', and 'body' are required")

    result = send_email(to=req.to, subject=req.subject, body=req.body)
    return result
