# Personal Automation Bot — Your Private AI Assistant

A private, single-user automation platform that acts as your personal AI intermediary. Talk to it via text or voice, and it handles your WhatsApp messages, emails, and reminders — so you never have to open those apps manually.


## What It Does

You open this web app instead of opening WhatsApp or Gmail. You speak or type a natural-language command. The bot understands it, takes the action, and confirms back to you.

**Examples of what you say:**

| You say | Bot does |
|---|---|
| "Send a message to Shubham at 6 PM let's go for tea" | Schedules a WhatsApp message to Shubham at 18:00 |
| "Send Shubham a message now — we'll have tea at 6" | Sends the WhatsApp message immediately |
| "Remind me at 11 PM to start my assignment" | Sets a reminder that pings you at 23:00 |
| "Email Riya the project report is delayed by 2 days" | Drafts and sends the email |
| "What reminders do I have today?" | Lists all scheduled reminders |
| "Cancel the reminder about assignment" | Deletes that reminder |


## Architecture Overview

```
┌─────────────────────────────────────────────────────┐
│                  YOUR BROWSER                        │
│  ┌──────────────────────────────────────────────┐   │
│  │         Chat UI  (Next.js Frontend)          │   │
│  │  [ Type here... ]  [ 🎤 Speak ]  [ Send ]   │   │
│  └──────────────────────────────────────────────┘   │
└────────────────────────┬────────────────────────────┘
                         │ HTTPS (auth-protected)
                         ▼
┌─────────────────────────────────────────────────────┐
│              NEXT.JS API LAYER                       │
│  /api/chat     → receives text/audio input           │
│  /api/auth     → login / session check               │
│  /api/reminders→ list / delete reminders             │
└──────────┬──────────────────────┬───────────────────┘
           │                      │
           ▼                      ▼
┌──────────────────┐   ┌─────────────────────────────┐
│  GROQ (NLP)      │   │    PYTHON FASTAPI BACKEND    │
│                  │   │                              │
│  Parses intent:  │   │  WhatsApp   →  whatsapp-web  │
│  - send_whatsapp │◄──│  Email      →  SMTP/Gmail    │
│  - send_email    │   │  Reminders  →  APScheduler   │
│  - set_reminder  │   │  Contacts   →  contacts.json │
│  - list_reminder │   │  Speech     →  Whisper API   │
│  - cancel_reminder    └─────────────────────────────┘
└──────────────────┘
           │
           ▼
┌─────────────────────────────────────────────────────┐
│                   DATABASE (SQLite)                  │
│  reminders table  |  contacts table  |  log table   │
└─────────────────────────────────────────────────────┘
```


## Tech Stack

### Frontend
| Layer | Technology | Why |
|---|---|---|
| UI Framework | **Next.js 15** (App Router) | Already set up, fast, easy deploy |
| Styling | **Tailwind CSS** | Quick clean UI |
| Voice Input | **Web Speech API** (browser-native) | No extra library needed |
| Auth UI | **NextAuth.js** with credentials | Simple single-user password login |

### Backend (Python)
| Layer | Technology | Why |
|---|---|---|
| API Server | **FastAPI** | Fast, async, easy to run |
| WhatsApp | **pywhatkit** or **whatsapp-web.js** bridge | Free, uses your WhatsApp Web session |
| Email | **smtplib** (Gmail SMTP) | No paid API needed |
| Scheduler | **APScheduler** | In-process job scheduling |
| Database | **SQLite** (via SQLAlchemy) | Zero setup, personal scale |
| AI / NLP | **Groq API** | Understands natural language commands and rewrites responses |
| Speech-to-Text | **OpenAI Whisper** (local or API) | Converts your voice to text |


## Project Structure (Planned)

```
automation/
├── app/                          # Next.js frontend
│   ├── page.tsx                  # Main chat page
│   ├── layout.tsx
│   └── api/
│       ├── chat/route.ts         # Receives user messages
│       ├── auth/[...nextauth]/   # Login handler
│       └── reminders/route.ts    # Reminder CRUD
│
├── backend/                      # Python FastAPI backend
│   ├── main.py                   # FastAPI app entry point
│   ├── ai/
│   │   └── groq.py               # Groq API — parse intent and polish responses
│   ├── actions/
│   │   ├── whatsapp.py           # Send WhatsApp messages
│   │   ├── email.py              # Send emails
│   │   └── reminder.py           # Create / list / cancel reminders
│   ├── scheduler/
│   │   └── jobs.py               # APScheduler setup + job runner
│   ├── db/
│   │   ├── models.py             # SQLAlchemy models
│   │   └── database.py           # SQLite connection
│   ├── contacts.json             # Your personal contact book
│   └── requirements.txt
│
├── .env.local                    # Secrets (never commit this)
├── .env.example                  # Template for required env vars
└── README.md
```


## How a Command Flows (Step by Step)

**Example: "Remind me at 11 PM to start my assignment"**

```
1. You type or speak into the chat UI
2. If voice → Web Speech API converts to text in-browser
3. Text is POST'd to /api/chat (Next.js)
4. Next.js forwards it to FastAPI backend
5. FastAPI sends text to Groq API:
     "User said: remind me at 11 PM to start my assignment
      Extract: { action, target_contact, message, time }"
6. Groq returns structured JSON:
     { "action": "set_reminder", "message": "start my assignment", "time": "23:00" }
7. FastAPI stores reminder in SQLite
8. APScheduler registers a job for 23:00
9. At 23:00 → bot sends you a notification in the chat / browser push
10. Chat UI shows: "Reminder set for 11:00 PM — 'start your assignment'"
```

**Example: "Send Shubham a message — let's have tea at 6"**

```
1. Same steps 1-6
2. Groq returns:
     { "action": "send_whatsapp", "contact": "Shubham", "message": "let's have tea at 6", "send_at": "now" }
3. FastAPI looks up "Shubham" in contacts.json → gets phone number
4. pywhatkit/whatsapp bridge sends message via WhatsApp Web
5. Chat UI confirms: "WhatsApp sent to Shubham"
```

The backend exposes `POST /chat/process` for Groq-powered intent parsing and response polishing.


## Local Speech-to-Text Service

This repo includes a lightweight FastAPI STT endpoint that runs Whisper locally via Transformers and exposes `POST /stt`.

**Run it:**

```bash
uvicorn main:app --reload --port 8000
```

**API contract:**

- `POST /stt`
- Body: `multipart/form-data` with `file=<audio.wav>`
- Response: `{ "text": "..." }`

> If port 8000 is already in use, run on another port (e.g. 8001) and update the Next.js `/api/stt` proxy accordingly.


## Security (Single-User Design)

Since this is only for you, security is kept simple but solid:

- **Password login** — one hardcoded username + bcrypt-hashed password in `.env`
- **Session token** — NextAuth JWT, expires after 7 days
- **No public registration** — no signup page, one user only
- **All secrets in `.env.local`** — API keys, password, SMTP credentials
- **Local SQLite** — your data never leaves your machine (unless deployed)
- **Optional: IP whitelist** — if deployed, restrict to your IP only



## Environment Variables Needed

Create a `.env.local` file:

```env
# Auth
BOT_USERNAME=your_username
BOT_PASSWORD_HASH=bcrypt_hash_of_your_password
NEXTAUTH_SECRET=random_secret_string

# AI
GROQ_API_KEY=...

# Email (Gmail)
GMAIL_USER=your@gmail.com
GMAIL_APP_PASSWORD=your_app_password

# Whisper (optional, for voice)
OPENAI_API_KEY=sk-...   # only if using Whisper API (not local)

# Backend URL
BACKEND_URL=http://localhost:8000
```


## Deployment Options

| Option | Description | Cost |
|---|---|---|
| **Local only** | Run on your PC, access via localhost | Free |
| **Home server** | Raspberry Pi or always-on PC, access from any device on same WiFi | Free |
| **VPS (Railway / Render)** | Deploy to cloud, access from anywhere | ~$5-7/month |
| **Vercel + Railway** | Next.js on Vercel, FastAPI on Railway | Free tier available |

> For WhatsApp automation: The service needs to stay running (not serverless) so the WhatsApp Web session stays active.


## Feature Roadmap

### Phase 1 — Core (Build First)
- [ ] Chat UI with text input
- [ ] Groq NLP intent parser
- [ ] WhatsApp send (immediate)
- [ ] Reminder system (set, list, cancel)
- [ ] Login / auth

### Phase 2 — Voice + Email
- [ ] Voice input via Web Speech API
- [ ] Email sending via Gmail SMTP
- [ ] WhatsApp scheduled messages

### Phase 3 — Power Features
- [ ] Contact book management from chat
- [ ] Recurring reminders ("every Monday remind me to...")
- [ ] Browser push notifications for reminders
- [ ] Chat history / log viewer
- [ ] "What did I send Shubham last week?" (message history)


## Limitations to Know Upfront

| Limitation | Detail |
|---|---|
| **WhatsApp** | Uses WhatsApp Web automation — not an official API. Must scan QR code once to authenticate. Works reliably for personal use. |
| **WhatsApp Business API** | Official API requires business verification + paid usage. Overkill for personal use. |
| **Scheduled WhatsApp messages** | pywhatkit opens WhatsApp Web and sends — your PC must be on and connected at send time. |
| **Gmail SMTP** | Requires "App Password" from Google (2FA must be enabled). Standard Gmail limits apply. |
| **Reminders** | Stored in-memory scheduler — if the backend restarts, it reloads jobs from SQLite automatically. |


## Quick Start (After Build)

```bash
# 1. Start Python backend
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# 2. Start Next.js frontend
cd ..
npm install
npm run dev

# 3. Open browser
# http://localhost:3000
# Login with your password → start chatting
```


*This is a private, single-user system. Built for personal productivity.*
