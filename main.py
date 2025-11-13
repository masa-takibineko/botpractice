# main.py
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.data_loader import load_all
from app.nlp.intent_rules import match_or_fallback
from app.core.renderer import render_response

app = FastAPI(title="Lodging FAQ Bot")

BASE_DIR = Path(__file__).resolve().parent
DATA = load_all(str(BASE_DIR / "data"))  # Renderでもローカルでも動くように

class ChatRequest(BaseModel):
    text: str
    lang: str = "ja"
    property_id: str | None = None

class ChatResponse(BaseModel):
    intent_key: str
    reply_text: str

@app.get("/healthz")
def healthz():
    return {"ok": True}

@app.get("/", include_in_schema=False)
def index():
    # プロジェクト直下の chat.html を返す
    return FileResponse(BASE_DIR / "chat.html")

@app.post("/api/chat", response_model=ChatResponse)
def chat_endpoint(req: ChatRequest):
    intent_key = match_or_fallback(req.text, DATA, lang=req.lang)
    reply_text = render_response(intent_key, DATA, lang=req.lang, property_id=req.property_id)
    return ChatResponse(intent_key=intent_key, reply_text=reply_text)
