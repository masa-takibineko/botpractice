# app/schemas.py
# 目的: 各CSVの期待ヘッダ/型の定義と軽量バリデータ群
from datetime import datetime

# 期待ヘッダ（順序も固定で検証）
EXPECTED_HEADERS = {
    "settings": [
        "property_id","lang","reservation_url","help_phone","help_hours","brand_name","faq_site_url"
    ],
    "intents": [
        "intent_key","lang","title","answer_type","policy_type","fallback_to","res_template_key","priority","active_flag"
    ],
    "synonyms": [
        "intent_key","lang","keyword"
    ],
    "responses": [
        "res_template_key","lang","body"
    ],
    "policy_texts": [
        "property_id","lang","type","title","body","last_updated","active_flag"
    ],
    "faq": [  # 任意
        "property_id","lang","question","answer","tags","priority","active_flag"
    ],
}

def as_bool(s: str) -> bool:
    return str(s).strip().lower() in ("true", "1", "yes")

def as_int(s: str) -> int:
    return int(str(s).strip())

def as_date(s: str) -> datetime.date:
    return datetime.strptime(str(s).strip(), "%Y-%m-%d").date()

def non_empty(s: str) -> str:
    v = str(s).strip()
    if not v:
        raise ValueError("empty string")
    return v
