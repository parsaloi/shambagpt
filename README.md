# ShambaGPT

> **Hackathon Team 4.0** — AI-powered agricultural advisory chatbot for small-scale Kenyan maize farmers, delivered as a WhatsApp-style conversational interface backed by KALRO research documents.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Architecture](#architecture)
3. [Prerequisites](#prerequisites)
4. [Setup & Installation](#setup--installation)
5. [Environment Variables](#environment-variables)
6. [Running the Backend](#running-the-backend)
7. [API Reference](#api-reference)
8. [Testing the API (without the frontend)](#testing-the-api-without-the-frontend)
9. [Frontend Integration Guide](#frontend-integration-guide)
10. [Demo Checklist (for the presentation)](#demo-checklist-for-the-presentation)
11. [Project Structure](#project-structure)

---

## Project Overview

ShambaGPT answers farming questions in **English, Swahili, and Sheng** by grounding every response in a private knowledge base of KALRO research papers embedded in a local ChromaDB vector store. The agent is powered by **Gemini 2.5 Flash** via Google Cloud Vertex AI.

**Knowledge base documents:**

| File | Content |
|---|---|
| `Maize-MANUAL.pdf` | KCEP Kenya Maize Production Manual (EU, 2016) |
| `Global_crop_impacts-1-2.pdf` | Fall Armyworm (FAW) — yield losses and action thresholds |
| `5691.pdf` | KALRO/KU paper on Maize Lethal Necrosis Disease (MLND) |
| `6104-Transgenic-Expression-of-Sugarcane.pdf` | Egerton University — MLN caused by MCMV+SCMV co-infection |
| `fagro-06-1277062.pdf` | Egerton University — biological pest control via flowering margins |

---

## Architecture

```
┌──────────────────────┐        HTTP/JSON        ┌───────────────────────┐
│  Web Chat UI         │ ──── POST /chat ───────► │  FastAPI (main.py)    │
│  (WhatsApp simulator)│ ◄─── { reply, session } ─│  port 8000            │
└──────────────────────┘                          │                       │
                                                  │  LangChain Agent      │
                                                  │  ┌─────────────────┐  │
                                                  │  │ maize_search()  │  │
                                                  │  │ ChromaDB        │  │
                                                  │  └─────────────────┘  │
                                                  │  Gemini 2.5 Flash     │
                                                  │  (Vertex AI)          │
                                                  └───────────────────────┘
```

Session state is held **in-memory** on the server. Each browser tab / WhatsApp conversation gets its own `session_id` UUID that carries conversation history across turns.

---

## Prerequisites

- Python 3.11+
- A Google Cloud project with **Vertex AI API** enabled
- Application Default Credentials configured (`gcloud auth application-default login`)

---

## Setup & Installation

```bash
# 1. Clone and enter the repo
git clone https://gitlab.com/parsaizme/shambagpt.git
cd shambagpt

# 2. Create and activate a virtual environment
python -m venv .venv

# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt
```

---

## Environment Variables

Create a `.env` file in the project root (never commit this file):

```dotenv
# Google Cloud project that has Vertex AI enabled
GOOGLE_CLOUD_PROJECT=your-gcp-project-id

# Optional: explicit region (defaults to us-central1)
# GOOGLE_CLOUD_REGION=us-central1
```

---

## Running the Backend

### API server (for the web chat UI)

```bash
uvicorn main:app --reload --port 8000
```

- API base URL: `http://localhost:8000`
- Interactive docs (Swagger UI): `http://localhost:8000/docs`
- Alternative docs (ReDoc): `http://localhost:8000/redoc`

### Terminal mode (original CLI, unchanged)

```bash
python main.py
```

---

## API Reference

### `GET /health`

Readiness probe — confirm the server is up before running the demo.

**Response `200`**
```json
{ "status": "ok" }
```

---

### `POST /chat`

Send a farmer message and receive an advisor reply.

**Request body**

| Field | Type | Required | Description |
|---|---|---|---|
| `message` | string | yes | The farmer's question (any language) |
| `session_id` | string | no | Omit on the first message; pass the returned value on all follow-ups |

**Response `200`**

| Field | Type | Description |
|---|---|---|
| `reply` | string | The advisor's response |
| `session_id` | string | UUID — store this and send it back with every follow-up message |

**Example request body**
```json
{
  "message": "Mahindi yangu yana majani ya njano, nifanye nini?",
  "session_id": "a1b2c3d4-..."
}
```

---

### `DELETE /sessions/{session_id}`

Clear the conversation history for a session (e.g., when the user taps "New Chat").

**Response `204 No Content`**

---

## Testing the API (without the frontend)

### Health check

**Linux / macOS (curl)**
```bash
curl http://localhost:8000/health
```

**Windows PowerShell**
```powershell
Invoke-RestMethod -Uri http://localhost:8000/health
```

---

### Start a new conversation

**Linux / macOS**
```bash
curl -s -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What are the signs of Fall Armyworm on maize?"}' | tee /tmp/reply.json

# The session_id is in the response — copy it for follow-up messages
```

**Windows PowerShell**
```powershell
# Tee-Object assigns $resp AND prints the response in one step
$body = @{ message = "What are the signs of Fall Armyworm on maize?" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://localhost:8000/chat `
  -ContentType "application/json" -Body $body |
  Tee-Object -Variable resp
$sid = $resp.session_id  # save for follow-up messages
```

---

### Continue the same conversation (multi-turn)

**Linux / macOS**
```bash
SESSION_ID="<paste session_id from above>"

curl -s -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d "{\"message\": \"Which insecticide is recommended?\", \"session_id\": \"$SESSION_ID\"}"
```

**Windows PowerShell**
```powershell
# $sid was set in the previous step
$body = @{ message = "Which insecticide is recommended?"; session_id = $sid } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://localhost:8000/chat `
  -ContentType "application/json" -Body $body |
  Tee-Object -Variable resp
$sid = $resp.session_id
```

---

### Ask in Swahili

**Linux / macOS**
```bash
curl -s -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Ninapanda mahindi mara ngapi kwa mwaka?"}'
```

**Windows PowerShell**
```powershell
$body = @{ message = "Ninapanda mahindi mara ngapi kwa mwaka?" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://localhost:8000/chat `
  -ContentType "application/json" -Body $body |
  Tee-Object -Variable resp
$sid = $resp.session_id
```

---

### Clear a session

**Linux / macOS**
```bash
curl -s -X DELETE http://localhost:8000/sessions/$SESSION_ID
```

**Windows PowerShell**
```powershell
Invoke-RestMethod -Method Delete -Uri "http://localhost:8000/sessions/$sid"
```

---

## Frontend Integration Guide

> For the team member building the web chat UI.

### Base URL

```
http://localhost:8000
```

Point this at the deployed URL once the backend is hosted.

### Conversation flow

```
1. User sends first message
   → POST /chat  { message }
   ← { reply, session_id }   ← STORE session_id in component state

2. User sends follow-up
   → POST /chat  { message, session_id }
   ← { reply, session_id }

3. User clicks "New Chat"
   → DELETE /sessions/{session_id}
   → clear session_id from state
```

### Minimal JavaScript fetch example

```js
// Start or continue a conversation
async function sendMessage(message, sessionId = null) {
  const res = await fetch("http://localhost:8000/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, session_id: sessionId }),
  });
  if (!res.ok) throw new Error(`API error ${res.status}`);
  return res.json(); // { reply: string, session_id: string }
}

// Clear history when user starts a new chat
async function clearSession(sessionId) {
  await fetch(`http://localhost:8000/sessions/${sessionId}`, { method: "DELETE" });
}
```

### CORS

CORS is fully open (`*`) while running locally. No extra headers are needed from the frontend during development.

### Error handling

On a `500` response the body is:
```json
{ "detail": "<error message>" }
```

Show a user-friendly fallback message in the UI rather than surfacing the raw error.

---

## Demo Checklist (for the presentation)

Use this before going live in front of the judges:

- [ ] `gcloud auth application-default login` — credentials refreshed
- [ ] `.env` file present with the correct `GOOGLE_CLOUD_PROJECT`
- [ ] `uvicorn main:app --reload --port 8000` running and `GET /health` returns `{ "status": "ok" }`
- [ ] Frontend dev server running and pointed at `http://localhost:8000`
- [ ] Test one English question end-to-end through the UI
- [ ] Test one Swahili question end-to-end through the UI
- [ ] Browser console shows no CORS or network errors

**Suggested demo script:**

1. Open the web chat UI — show the WhatsApp-style interface
2. Ask: *"What are the early signs of Maize Lethal Necrosis Disease?"*
3. Follow up: *"How do I prevent it spreading to the rest of my farm?"*
4. Switch to Swahili: *"Ninatumia mbolea gani kwa mahindi yangu?"*
5. Briefly show `http://localhost:8000/docs` to highlight the clean API surface

---

## Project Structure

```
shambagpt/
├── main.py            # FastAPI app + LangChain agent (primary entry point)
├── chat.py            # Earlier terminal prototype (reference)
├── retriever.py       # RAG retriever helpers
├── extract_text.py    # PDF ingestion & ChromaDB population script
├── requirements.txt   # Python dependencies
├── .env               # GCP credentials (DO NOT COMMIT)
├── chroma_db/         # Persisted vector store
└── data/              # Source PDF manuals
```

---

## License

See [LICENSE](LICENSE).