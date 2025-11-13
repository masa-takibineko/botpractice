from fastapi import FastAPI
from pydantic import BaseModel
from app.data_loader import load_all
from app.nlp.intent_rules import match_or_fallback
from app.core.renderer import render_response

app = FastAPI()

DATA = load_all("data")

class ChatRequest(BaseModel):
    text: str
    lang: str = "ja"
    property_id: str | None = None

class ChatResponse(BaseModel):
    intent_key: str
    reply_text: str

@app.post("/api/chat", response_model=ChatResponse)
def chat_endpoint(req: ChatRequest):
    intent_key = match_or_fallback(req.text, DATA, lang=req.lang)
    reply_text = render_response(intent_key, DATA, lang=req.lang, property_id=req.property_id)
    return ChatResponse(intent_key=intent_key, reply_text=reply_text)
