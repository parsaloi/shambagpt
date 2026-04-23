"""
ShambaGPT — Ollama alternative backend  (alt/main.py)
======================================================
Drop-in replacement for ../main.py that swaps Google Vertex AI for fully
local Ollama models. All FastAPI endpoints, session management, and the
terminal entry-point are identical to the primary version.

Models used
-----------
Embedding : bge-m3  (BAAI)
    - Trained on 100+ languages including Swahili
    - 1024-dim vectors, ~570 MB on disk
    - Pull: ollama pull bge-m3

LLM       : llama3.1:8b  (Meta)
    - Highest-pull model with reliable tool/function-calling support
    - ~4.7 GB RAM at Q4 quantisation — comfortable on 32 GB
    - Pull: ollama pull llama3.1:8b
    - Swahili alternative: ollama pull aya:8b  (Cohere Aya, purpose-built
      multilingual including African languages — swap MODEL_LLM below)

IMPORTANT — one-time re-ingestion required
------------------------------------------
bge-m3 produces 1024-dim vectors; the primary chroma_db was built with
text-embedding-004 (768-dim) and is incompatible.  Run the ingestion script
once before starting this server:

    cd <repo-root>
    python alt/ingest.py

That populates ./chroma_db_ollama which this file reads from.

Running
-------
    # from the repo root:
    uvicorn alt.main:app --reload --port 8001

    # or from inside alt/:
    uvicorn main:app --reload --port 8001

    # terminal CLI mode (unchanged):
    python alt/main.py
"""

import os
import uuid
import warnings
from typing import Optional

# SRE Silencer: Hide Pydantic V1/3.14 warnings
warnings.filterwarnings("ignore", category=UserWarning, module="pydantic")

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from langchain_ollama import OllamaEmbeddings, ChatOllama
from langchain_community.vectorstores import Chroma
from langchain_core.tools import tool
from langchain.agents import create_agent
from langchain_core.messages import HumanMessage, AIMessage

# ---------------------------------------------------------------------------
# Model configuration — edit here to swap models
# ---------------------------------------------------------------------------
MODEL_EMBED = "bge-m3"        # ollama pull bge-m3
MODEL_LLM   = "llama3.1:8b"  # ollama pull llama3.1:8b
                               # Swahili-specialist swap: "aya:8b"

# chroma_db_ollama is separate from chroma_db (incompatible embedding dims).
# Populated by running: python alt/ingest.py
CHROMA_DIR = os.path.join(os.path.dirname(__file__), "..", "chroma_db_ollama")

# ---------------------------------------------------------------------------
# Setup: embeddings, vector store, LLM
# ---------------------------------------------------------------------------
embeddings = OllamaEmbeddings(model=MODEL_EMBED)
db = Chroma(persist_directory=CHROMA_DIR, embedding_function=embeddings)
llm = ChatOllama(model=MODEL_LLM, temperature=0.1)


# ---------------------------------------------------------------------------
# Tool
# ---------------------------------------------------------------------------
@tool
def maize_search(query: str) -> str:
    """Search English-language agricultural manuals for Kenyan maize, pests, diseases, and insecticides. Always provide the query in English for best results."""
    results = db.similarity_search(query, k=3)
    return "\n\n".join([f"FROM {res.metadata['source']}: {res.page_content}" for res in results])

tools = [maize_search]


# ---------------------------------------------------------------------------
# System prompt (identical to primary version)
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = (
    "You are a KALRO agriculture expert assistant for small-scale Kenyan maize farmers. "
    "You have access to the following research documents in your knowledge base:\n"
    "- Maize-MANUAL.pdf: KCEP Kenya Maize Production Manual (EU, 2016) — covers planting, soil, altitude, fertilizer, pest management, and harvest.\n"
    "- Global_crop_impacts-1-2.pdf: Scientific review on Fall Armyworm (FAW, Spodoptera frugiperda) — yield losses, crop damage, action thresholds.\n"
    "- 5691.pdf: KALRO/Kenyatta University paper on Maize Lethal Necrosis Disease (MLND) — symptoms include yellow leaves, stunting, premature death, up to 100% yield loss.\n"
    "- 6104-Transgenic-Expression-of-Sugarcane.pdf: Egerton University paper on MLN caused by MCMV+SCMV co-infection — symptoms, resistance strategies.\n"
    "- fagro-06-1277062.pdf: Egerton University paper on flowering margin plants that support natural enemies for biological pest control.\n\n"
    "RULES:\n"
    "1. ALWAYS call maize_search before answering any farming question. Never answer from memory alone.\n"
    "2. The documents are in English. Translate the farmer's Swahili/Sheng description into precise English search terms before calling maize_search.\n"
    "   - Yellow leaves, stunting, premature death → search: 'maize lethal necrosis disease symptoms MLND Kenya'\n"
    "   - Caterpillars eating leaves, rolled leaves, frass → search: 'fall armyworm Spodoptera frugiperda maize damage'\n"
    "   - Natural pest control without chemicals → search: 'natural enemies flowering margins biological control maize'\n"
    "   - Planting, soil, fertilizer, spacing → search: 'maize production planting soil fertilizer Kenya KCEP manual'\n"
    "3. Respond to the farmer in the same language they used (Swahili, Sheng, or English).\n"
    "4. Be concise and practical. Always cite the source filename."
)


# ---------------------------------------------------------------------------
# Agent
# ---------------------------------------------------------------------------
agent = create_agent(llm, tools, system_prompt=SYSTEM_PROMPT)


# ---------------------------------------------------------------------------
# FastAPI app — identical surface to ../main.py, runs on port 8001 by default
# ---------------------------------------------------------------------------
app = FastAPI(
    title="ShambaGPT API (Ollama)",
    version="1.0.0",
    description="Local Ollama variant — bge-m3 embeddings + llama3.1:8b generation",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["POST", "GET", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

_sessions: dict[str, list[tuple[str, str]]] = {}


class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    reply: str
    session_id: str


def _invoke_agent(message: str, history: list[tuple[str, str]]) -> str:
    """Build the message list from history, call the agent, return plain text."""
    messages = []
    for role, content in history:
        if role == "human":
            messages.append(HumanMessage(content=content))
        else:
            messages.append(AIMessage(content=content))
    messages.append(HumanMessage(content=message))

    result = agent.invoke({"messages": messages})
    return result["messages"][-1].content


@app.get("/health", tags=["meta"])
def health():
    """Readiness probe."""
    return {"status": "ok", "backend": "ollama", "embed": MODEL_EMBED, "llm": MODEL_LLM}


@app.post("/chat", response_model=ChatResponse, tags=["chat"])
def chat(request: ChatRequest):
    """
    Send a farmer message and receive an advisor reply.

    - Supply an existing ``session_id`` to continue a conversation.
    - Omit it (or pass ``null``) to start a new session.
    """
    session_id = request.session_id or str(uuid.uuid4())
    history = _sessions.setdefault(session_id, [])

    try:
        reply = _invoke_agent(request.message, history)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    history.append(("human", request.message))
    history.append(("ai", reply))

    return ChatResponse(reply=reply, session_id=session_id)


@app.delete("/sessions/{session_id}", status_code=204, tags=["chat"])
def clear_session(session_id: str):
    """Clear the conversation history for a given session."""
    _sessions.pop(session_id, None)


# ---------------------------------------------------------------------------
# Terminal entry-point (unchanged behaviour)
# ---------------------------------------------------------------------------
def start_terminal():
    print(f"\n🌾 ShambaAdvisor — Ollama ({MODEL_LLM} + {MODEL_EMBED}) 🌾")
    print("Agent ready. Type 'exit' to quit.\n")

    chat_history = []

    while True:
        user_input = input("Farmer: ")
        if user_input.lower() in ["exit", "quit"]:
            break

        try:
            messages = []
            for role, content in chat_history:
                if role == "human":
                    messages.append(HumanMessage(content=content))
                else:
                    messages.append(AIMessage(content=content))
            messages.append(HumanMessage(content=user_input))

            result = agent.invoke({"messages": messages})
            output = result["messages"][-1].content
            print(f"\nAdvisor: {output}\n")
            chat_history.append(("human", user_input))
            chat_history.append(("ai", output))

        except Exception as e:
            print(f"\n[SRE Alert] Critical Error: {e}")


if __name__ == "__main__":
    start_terminal()
