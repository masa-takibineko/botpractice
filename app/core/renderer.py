# 目的: intents / policy_texts / settings / responses を合成して“最終回答テキスト”を生成する
# I/O:
#   render_response(intent_key: str, data: dict, *, lang="ja", property_id=None) -> str
#     - 完成済みの回答テキスト（LINEなどにそのまま返せる文字列）
# 前提:
#   data は data_loader.load_all() の戻り値
#   複数施設に対応できるよう property_id を選べる。未指定なら最初の施設を使う。

from typing import Dict, List, Optional
from datetime import datetime

def _pick_settings(data: Dict[str, List[dict]], *, lang: str, property_id: Optional[str]):
    # lang一致、property_id一致を優先して settings を1行選ぶ
    settings_rows = [s for s in data["settings"] if s["lang"] == lang]
    if property_id:
        settings_rows = [s for s in settings_rows if s["property_id"] == property_id]
    if not settings_rows:
        # 最低限のフォールバック（どれも無い場合は全体から1つ）
        settings_rows = data["settings"][:1]
    if not settings_rows:
        raise ValueError("No settings rows available.")
    return settings_rows[0]

def _pick_intent_row(data: Dict[str, List[dict]], intent_key: str, *, lang: str):
    rows = [i for i in data["intents"] if i["intent_key"] == intent_key and i["lang"] == lang and i["active_flag"]]
    if rows:
        # priority が小さいほど優先
        rows.sort(key=lambda r: int(r.get("priority", 999)))
        return rows[0]
    # 見つからなければ reservation_redirect にフェールセーフ
    fb = [i for i in data["intents"] if i["intent_key"] == "reservation_redirect" and i["lang"] == lang and i["active_flag"]]
    if fb:
        fb.sort(key=lambda r: int(r.get("priority", 999)))
        return fb[0]
    raise ValueError(f"Intent '{intent_key}' not found and no reservation_redirect fallback available.")

def _pick_policy_text(data: Dict[str, List[dict]], *, property_id: str, lang: str, policy_type: str) -> Optional[dict]:
    rows = [
        p for p in data["policy_texts"]
        if p["property_id"] == property_id and p["lang"] == lang and p["type"] == policy_type and p["active_flag"]
    ]
    if not rows:
        return None
    # last_updated の新しいものを優先
    def _as_date(s: str):
        return datetime.strptime(str(s), "%Y-%m-%d").date()
    rows.sort(key=lambda r: _as_date(r["last_updated"]), reverse=True)
    return rows[0]

def _pick_template(data: Dict[str, List[dict]], *, res_template_key: str, lang: str) -> str:
    rows = [r for r in data["responses"] if r["res_template_key"] == res_template_key and r["lang"] == lang]
    if not rows:
        # 言語が無ければどれか1つ（最悪）を返す
        rows = [r for r in data["responses"] if r["res_template_key"] == res_template_key]
    if not rows:
        raise ValueError(f"Template '{res_template_key}' not found.")
    return rows[0]["body"]

def _safe_format(template: str, values: dict) -> str:
    # 欠けたキーがあっても落ちないようにデフォルト空文字で埋める
    class _Default(dict):
        def __missing__(self, key):
            return ""
    return template.format_map(_Default(values))

def render_response(intent_key: str, data: Dict[str, List[dict]], *, lang: str = "ja", property_id: Optional[str] = None) -> str:
    # 1) 施設設定を選ぶ（予約URLや電話などの導線）
    settings = _pick_settings(data, lang=lang, property_id=property_id)
    prop_id = settings["property_id"]

    # 2) 意図行を選ぶ（返し方の定義）
    intent = _pick_intent_row(data, intent_key, lang=lang)

    title = intent.get("title", "")
    answer_type = intent.get("answer_type", "")
    policy_type = intent.get("policy_type", "")
    res_template_key = intent.get("res_template_key", "static_answer_basic")

    # 3) 必要に応じて本文やリンクを集める
    body = ""
    policy_link_or_none = ""
    if answer_type == "policy_link" and policy_type:
        policy = _pick_policy_text(data, property_id=prop_id, lang=lang, policy_type=policy_type)
        if policy:
            body = policy.get("body", "")
        # 詳細はFAQサイトに誘導（なければ空文字）
        policy_link_or_none = settings.get("faq_site_url", "")

    # 予約URLなどの導線
    reservation_url = settings.get("reservation_url", "")
    help_phone = settings.get("help_phone", "")
    help_hours = settings.get("help_hours", "")
    brand_name = settings.get("brand_name", "")

    # 4) テンプレを選び、差し込み
    template = _pick_template(data, res_template_key=res_template_key, lang=lang)
    rendered = _safe_format(template, {
        "title": title,
        "body": body,
        "policy_link_or_none": policy_link_or_none,
        "reservation_url": reservation_url,
        "help_phone": help_phone,
        "help_hours": help_hours,
        "brand_name": brand_name,
    })
    return rendered
