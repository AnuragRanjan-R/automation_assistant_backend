import json
import os
import re
from typing import Any

import httpx
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
GROQ_BASE_URL = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")


def _messages_for_intent(user_message: str) -> list[dict[str, str]]:
    return [
        {
            "role": "system",
            "content": (
                "You are an intent parser for a personal automation chatbot. "
                "Return only valid JSON with these keys: "
                "action, contact, to, subject, body, message, response, confidence, metadata. "
                "Use action values like send_whatsapp, send_email, greet, unknown. "
                "For send_whatsapp: extract 'contact' (recipient name) and 'message' (the text to send). "
                "For send_email: extract 'to' (recipient email), 'subject', and 'body'. "
                "When composing an email body, expand the user's request into a clear, polite, "
                "and descriptive draft using only the details provided. Add a greeting and a closing. "
                "Keep facts faithful and do not invent specifics. "
                "metadata should be an object. Do not wrap the JSON in markdown."
            ),
        },
        {
            "role": "user",
            "content": user_message,
        },
    ]


def _messages_for_response(user_message: str, draft_response: str) -> list[dict[str, str]]:
    return [
        {
            "role": "system",
            "content": (
                "You rewrite chatbot replies for a personal automation app. "
                "Choose the response format based on the user's message type. "
                "If it is logistics (time, venue, address, schedule, deadline), reply as short bullet points "
                "with only the necessary facts. "
                "If it needs explanation (requests, complaints, apologies, updates, proposals), reply in a "
                "longer, descriptive paragraph (4-7 sentences). "
                "Keep it natural, helpful, and accurate. "
                "Do not add facts that are not present in the draft. "
                "Return plain text only."
            ),
        },
        {
            "role": "user",
            "content": f"User message: {user_message}\n\nDraft reply: {draft_response}",
        },
    ]


def _clean_json_content(content: str) -> str:
    content = content.strip()
    if content.startswith("```"):
        content = re.sub(r"^```(?:json)?\s*", "", content)
        content = re.sub(r"\s*```$", "", content)
    return content.strip()


async def _chat_completions(messages: list[dict[str, str]], temperature: float = 0.2) -> str:
    if not GROQ_API_KEY:
        raise RuntimeError("Groq API key not configured in .env")

    payload = {
        "model": GROQ_MODEL,
        "messages": messages,
        "temperature": temperature,
    }

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(f"{GROQ_BASE_URL}/chat/completions", headers=headers, json=payload)

    response.raise_for_status()
    data = response.json()

    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError("Unexpected Groq response format") from exc


async def parse_chat_intent(user_message: str) -> dict[str, Any]:
    raw_content = await _chat_completions(_messages_for_intent(user_message), temperature=0)
    cleaned_content = _clean_json_content(raw_content)

    try:
        parsed = json.loads(cleaned_content)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Groq returned invalid JSON: {cleaned_content}") from exc

    if not isinstance(parsed, dict):
        raise RuntimeError("Groq intent payload must be a JSON object")

    return parsed


async def polish_chat_response(user_message: str, draft_response: str) -> str:
    refined_response = await _chat_completions(_messages_for_response(user_message, draft_response), temperature=0.4)
    return refined_response.strip()
