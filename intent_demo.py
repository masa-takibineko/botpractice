# 目的: 1行テキストを与えて意図判定の結果（intent_key）だけ見る簡易CLI
# 使い方: python intent_demo.py "チェックイン何時？"
import sys
from app.data_loader import load_all
from app.nlp.intent_rules import match_intent, match_or_fallback

def main():
    if len(sys.argv) < 2:
        print("Usage: python intent_demo.py '<text>' [lang]")
        sys.exit(1)
    text = sys.argv[1]
    lang = sys.argv[2] if len(sys.argv) > 2 else "ja"

    data = load_all("data")
    m = match_intent(text, data, lang=lang)
    if m:
        print(f"INTENT ✅  {m['intent_key']}  (score={m['score']}, source={m['source']})")
    else:
        fb = match_or_fallback(text, data, lang=lang)
        print(f"FALLBACK → {fb}")

if __name__ == "__main__":
    main()
