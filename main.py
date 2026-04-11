from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from ai.groq import parse_chat_intent, polish_chat_response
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


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    success: bool
    intent: dict[str, Any] | None = None
    response: str | None = None
    raw_model_output: dict[str, Any] | None = None
    action_result: dict[str, Any] | None = None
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


@app.post("/chat/process", response_model=ChatResponse)
async def chat_process(req: ChatRequest):
    if not req.message:
        raise HTTPException(status_code=400, detail="'message' is required")

    try:
        intent = await parse_chat_intent(req.message)
    except Exception as exc:
        return ChatResponse(success=False, error=str(exc))

    action_result: dict[str, Any] | None = None
    action = str(intent.get("action", "")).lower().strip()

    if action == "send_email":
        to = intent.get("to") or intent.get("target") or intent.get("recipient")
        subject = intent.get("subject") or "Message from Personal Automation Bot"
        body = intent.get("body") or intent.get("message")

        if to and body:
            action_result = send_email(to=str(to), subject=str(subject), body=str(body))
        else:
            action_result = {
                "success": False,
                "error": "Missing email fields in intent. Required: recipient and body.",
            }

    draft_response = intent.get("response") or (
        f"I understood your request as {intent.get('action', 'unknown')}."
    )

    if action == "send_email" and action_result is not None:
        if action_result.get("success"):
            draft_response = "Email sent successfully."
        else:
            draft_response = f"I could not send the email: {action_result.get('error', 'Unknown error')}"

    try:
        processed_response = await polish_chat_response(req.message, draft_response)
    except Exception:
        processed_response = draft_response

    return ChatResponse(
        success=True,
        intent=intent,
        response=processed_response,
        raw_model_output=intent,
        action_result=action_result,
    )
