# 目的: 1行のユーザー入力を与えて、意図判定 → renderer で最終テキストを出す簡易CLI
# 使い方例:
#   python render_demo.py "チェックインは何時から？"
#   python render_demo.py "空室ありますか？"
#
# ※ 先に data/ に CSV を置き、check_data.py が OK になっていること

import sys
from app.data_loader import load_all
from app.nlp.intent_rules import match_or_fallback
from app.core.renderer import render_response

def main():
    if len(sys.argv) < 2:
        print("Usage: python render_demo.py '<text>' [lang] [property_id]")
        sys.exit(1)
    text = sys.argv[1]
    lang = sys.argv[2] if len(sys.argv) > 2 else "ja"
    prop = sys.argv[3] if len(sys.argv) > 3 else None

    data = load_all("data")
    intent_key = match_or_fallback(text, data, lang=lang, default_intent="reservation_redirect")
    print(f"[intent] {intent_key}")

    msg = render_response(intent_key, data, lang=lang, property_id=prop)
    print("----- reply -----")
    print(msg)

if __name__ == "__main__":
    main()
