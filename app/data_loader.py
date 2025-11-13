# app/data_loader.py
# 目的: CSVを読み込み、ヘッダ検証と型チェックを行った上でPython構造にする。
import csv, os
from typing import Dict, List
from app.schemas import EXPECTED_HEADERS, as_bool, as_int, as_date, non_empty

# 各CSVの型マップ（列名→型変換関数）
TYPE_MAPS = {
    "settings": {
        "property_id": non_empty, "lang": non_empty, "reservation_url": non_empty,
        "help_phone": non_empty, "help_hours": non_empty, "brand_name": non_empty, "faq_site_url": non_empty,
    },
    "intents": {
        "intent_key": non_empty, "lang": non_empty, "title": non_empty,
        "answer_type": non_empty, "policy_type": (lambda x: str(x).strip()),  # 空許容
        "fallback_to": non_empty, "res_template_key": non_empty,
        "priority": as_int, "active_flag": as_bool,
    },
    "synonyms": {
        "intent_key": non_empty, "lang": non_empty, "keyword": non_empty,
    },
    "responses": {
        "res_template_key": non_empty, "lang": non_empty, "body": non_empty,
    },
    "policy_texts": {
        "property_id": non_empty, "lang": non_empty, "type": non_empty,
        "title": non_empty, "body": non_empty, "last_updated": as_date, "active_flag": as_bool,
    },
    "faq": {
        "property_id": non_empty, "lang": non_empty, "question": non_empty,
        "answer": non_empty, "tags": (lambda x: str(x)), "priority": as_int, "active_flag": as_bool,
    },
}

REQUIRED_TABLES = ["settings","intents","synonyms","responses","policy_texts"]  # faqは任意

def _read_csv(path: str, expected_header: List[str]) -> List[Dict]:
    with open(path, "r", encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        if header != expected_header:
            raise ValueError(f"Header mismatch in {os.path.basename(path)}.\nExpected: {expected_header}\nFound:    {header}")
        rows = []
        for i, row in enumerate(reader, start=2):
            # 空行スキップ（全列空）
            if all((c is None or str(c).strip() == "") for c in row):
                continue
            rows.append(dict(zip(header, row)))
        return rows

def _coerce_types(table: str, rows: List[Dict]) -> List[Dict]:
    tmap = TYPE_MAPS[table]
    out = []
    for idx, r in enumerate(rows, start=2):
        coerced = {}
        for k, conv in tmap.items():
            try:
                coerced[k] = conv(r.get(k, ""))
            except Exception as e:
                raise ValueError(f"{table}.csv line {idx} column '{k}' type error: {e}")
        out.append(coerced)
    return out

def load_all(data_dir: str) -> Dict[str, List[Dict]]:
    data: Dict[str, List[Dict]] = {}
    # 必須テーブル
    for t in REQUIRED_TABLES:
        path = os.path.join(data_dir, f"{t}.csv")
        rows = _read_csv(path, EXPECTED_HEADERS[t])
        data[t] = _coerce_types(t, rows)
    # 任意テーブル（存在すれば読む）
    optional = "faq"
    path = os.path.join(data_dir, f"{optional}.csv")
    if os.path.exists(path):
        rows = _read_csv(path, EXPECTED_HEADERS[optional])
        data[optional] = _coerce_types(optional, rows)
    # 参照整合（軽量チェック）
    _light_referential_checks(data)
    return data

def _light_referential_checks(data: Dict[str, List[Dict]]) -> None:
    # intents.res_template_key が responses に存在するか
    res_keys = {r["res_template_key"] for r in data["responses"]}
    bad = [i["res_template_key"] for i in data["intents"] if i["res_template_key"] not in res_keys]
    if bad:
        raise ValueError(f"Unknown res_template_key in intents: {sorted(set(bad))}")

    # synonyms.intent_key が intents に存在するか
    intent_keys = {i["intent_key"] for i in data["intents"] if i["active_flag"]}
    bad2 = [s["intent_key"] for s in data["synonyms"] if s["intent_key"] not in intent_keys]
    if bad2:
        raise ValueError(f"Unknown intent_key in synonyms: {sorted(set(bad2))}")

    # policy_texts は active=true のみ有効（ここでは警告なし/将来の多言語選択で使う）
    # settings は property_id,lang の最低1行があること（既に非空検証済み）
    if not data["settings"]:
        raise ValueError("settings.csv has no rows")
