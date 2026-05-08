from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from ai.groq import parse_chat_intent, polish_chat_response
from actions.whatsapp import send_whatsapp
from actions.email import send_email
from stt_service.stt import create_stt_pipeline, transcribe_upload

app = FastAPI(title="Personal Automation Bot")
audio_pipeline: Any | None = None

# Allow the Next.js frontend on localhost:3000
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def load_stt_model() -> None:
    global audio_pipeline
    audio_pipeline = create_stt_pipeline()


# ── Request / Response models ─────────────────────────────────────────────────


class EmailRequest(BaseModel):
    to: str
    subject: str
    body: str


class EmailResponse(BaseModel):
    success: bool
    error: str | None = None


class WhatsAppRequest(BaseModel):
    contact: str
    message: str


class WhatsAppResponse(BaseModel):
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


@app.post("/stt")
async def stt(file: UploadFile = File(...)) -> dict[str, str]:
    if audio_pipeline is None:
        raise HTTPException(status_code=503, detail="Model not ready yet")

    if not file.filename:
        raise HTTPException(status_code=400, detail="Audio file is required")

    text = await transcribe_upload(file, audio_pipeline)
    return {"text": text}


@app.post("/email/send", response_model=EmailResponse)
def email_send(req: EmailRequest):
    if not req.to or not req.subject or not req.body:
        raise HTTPException(status_code=400, detail="'to', 'subject', and 'body' are required")

    result = send_email(to=req.to, subject=req.subject, body=req.body)
    return result


@app.post("/whatsapp/send", response_model=WhatsAppResponse)
async def whatsapp_send(req: WhatsAppRequest):
    if not req.contact or not req.message:
        raise HTTPException(status_code=400, detail="'contact' and 'message' are required")

    try:
        result = await send_whatsapp(contact=req.contact, message=req.message)
        return result
    except Exception as exc:
        return WhatsAppResponse(success=False, error=str(exc))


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

    elif action == "send_whatsapp":
        contact = intent.get("contact")
        message = intent.get("message")

        if contact and message:
            try:
                result = await send_whatsapp(contact, message)
                action_result = result
            except Exception as exc:
                action_result = {"success": False, "error": str(exc)}
        else:
            action_result = {
                "success": False,
                "error": "Missing WhatsApp fields in intent. Required: contact and message.",
            }

    draft_response = intent.get("response") or (
        f"I understood your request as {intent.get('action', 'unknown')}."
    )

    if action_result is not None:
        if action_result.get("success"):
            if action == "send_email":
                draft_response = "Email sent successfully."
            elif action == "send_whatsapp":
                contact = intent.get("contact", "recipient")
                draft_response = f"WhatsApp message sent to {contact}"
        else:
            error_msg = action_result.get("error", "Unknown error")
            draft_response = f"I encountered an error: {error_msg}"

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