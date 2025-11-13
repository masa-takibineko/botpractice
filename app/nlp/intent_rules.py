# 目的: synonyms.csv でルールベース意図判定を行う
# I/O:
#   match_intent(user_text: str, data: dict, *, lang="ja", min_score=1) -> dict | None
#     返り値例: {"intent_key": "parking", "score": 2, "source": "rules"}
#   match_or_fallback(user_text, data, default_intent="reservation_redirect") -> intent_key
#
# 前提:
#   data は data_loader.load_all() の戻り値
#   synonyms: [{intent_key, lang, keyword}, ...]
#   intents:   [{intent_key, lang, ... active_flag, priority}, ...]

from typing import Optional, Dict, List
from app.nlp.normalizer import normalize

def _build_index(data: Dict[str, List[dict]], lang: str):
    # 有効な意図だけ対象
    active_intents = {i["intent_key"] for i in data["intents"] if i["active_flag"] and i["lang"] == lang}
    # lang一致のキーワードのみ
    syn_rows = [s for s in data["synonyms"] if s["lang"] == lang and s["intent_key"] in active_intents]
    # 正規化したキーワードを保持
    index = {}
    for s in syn_rows:
        key = s["intent_key"]
        kw  = normalize(s["keyword"])
        index.setdefault(key, set()).add(kw)
    return index, active_intents

def match_intent(user_text: str, data: Dict[str, List[dict]], *, lang: str = "ja", min_score: int = 1) -> Optional[Dict]:
    if not user_text.strip():
        return None
    idx, active = _build_index(data, lang)
    q = normalize(user_text)

    best_key = None
    best_score = 0

    # ルール: 部分一致の“件数”をスコアに（重複語は1回として数える）
    for intent_key, kws in idx.items():
        score = 0
        for kw in kws:
            if kw and kw in q:
                score += 1
        if score > best_score:
            best_key, best_score = intent_key, score

    if best_key and best_score >= min_score:
        return {"intent_key": best_key, "score": best_score, "source": "rules"}
    return None

def match_or_fallback(user_text: str, data: Dict[str, List[dict]], *, lang: str = "ja", default_intent: str = "reservation_redirect") -> str:
    m = match_intent(user_text, data, lang=lang)
    if m:
        return m["intent_key"]
    # ルールに引っかからなければ安全に予約導線へ
    return default_intent
