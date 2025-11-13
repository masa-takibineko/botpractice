# app/api/line_webhook.py
# 目的: LINE Webhookの受け口。署名検証→意図判定→renderer→LINE返信までを行う。

import os
import hmac
import hashlib
import base64
import json
from typing import Dict, Any, List

import requests
from fastapi import APIRouter, Request, Header, HTTPException

from dotenv import load_dotenv
from app.data_loader import load_all
from app.nlp.intent_rules import match_or_fallback
from app.core.renderer import render_response

load_dotenv()  # .envから環境変数を読み込み（本番では別の方法でもOK）

LINE_CHANNEL_SECRET = os.getenv("LINE_CHANNEL_SECRET", "")
LINE_CHANNEL_ACCESS_TOKEN = os.getenv("LINE_CHANNEL_ACCESS_TOKEN", "")

if not LINE_CHANNEL_SECRET or not LINE_CHANNEL_ACCESS_TOKEN:
    print("⚠️ LINE_CHANNEL_SECRET / LINE_CHANNEL_ACCESS_TOKEN が設定されていません。")

router = APIRouter()

# 起動時にデータを一度だけ読み込んでキャッシュ（変更したら再起動で反映）
DATA = load_all("data")

def verify_signature(body: bytes, x_line_signature: str) -> bool:
    """LINE署名の検証"""
    if not LINE_CHANNEL_SECRET:
        return False
    hash_ = hmac.new(
        LINE_CHANNEL_SECRET.encode("utf-8"),
        body,
        hashlib.sha256
    ).digest()
    expected_sig = base64.b64encode(hash_).decode("utf-8")
    return hmac.compare_digest(expected_sig, x_line_signature)

def reply_to_line(reply_token: str, messages: List[Dict[str, Any]]) -> None:
    """LINEの返信APIを叩く（テキストのみ想定）"""
    if not LINE_CHANNEL_ACCESS_TOKEN:
        print("⚠️ LINE_CHANNEL_ACCESS_TOKEN 未設定のため、LINEへの返信はスキップします。")
        return
    url = "https://api.line.me/v2/bot/message/reply"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {LINE_CHANNEL_ACCESS_TOKEN}",
    }
    payload = {
        "replyToken": reply_token,
        "messages": messages,
    }
    resp = requests.post(url, headers=headers, data=json.dumps(payload))
    if resp.status_code != 200:
        print(f"❌ LINE reply API error: {resp.status_code} {resp.text}")

@router.post("/line")
async def line_webhook(
    request: Request,
    x_line_signature: str = Header(None, alias="X-Line-Signature"),
):
    """LINE Webhookエンドポイント
    - URL: /webhook/line
    - 署名検証
    - テキストメッセージのみ対応
    """
    body_bytes = await request.body()

    # 署名検証
    if not x_line_signature or not verify_signature(body_bytes, x_line_signature):
        raise HTTPException(status_code=400, detail="Invalid signature")

    try:
        payload = json.loads(body_bytes.decode("utf-8"))
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    events = payload.get("events", [])
    for ev in events:
        ev_type = ev.get("type")
        if ev_type != "message":
            continue

        message = ev.get("message", {})
        msg_type = message.get("type")
        if msg_type != "text":
            continue

        user_text = message.get("text", "").strip()
        reply_token = ev.get("replyToken")

        # 意図判定→回答生成
        intent_key = match_or_fallback(user_text, DATA, lang="ja", default_intent="reservation_redirect")
        reply_text = render_response(intent_key, DATA, lang="ja", property_id=None)

        # 長すぎるとLINEに怒られるので一応1000文字くらいでカット
        reply_text = reply_text[:1000]

        messages = [
            {
                "type": "text",
                "text": reply_text,
            }
        ]
        if reply_token:
            reply_to_line(reply_token, messages)

    # LINE側には200だけ返しておけばOK
    return {"status": "ok"}
