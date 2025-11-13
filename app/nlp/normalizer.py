# 目的: ユーザー入力を照合しやすい形に正規化する（日本語最小版）
# I/O:
#   normalize(text: str) -> str  # 全角/半角・ひら/カナのゆるめ正規化を行い小文字化

import unicodedata

_HIRA_TO_KATA_OFFSET = ord("ァ") - ord("ぁ")

def _hira_to_kata(s: str) -> str:
    out = []
    for ch in s:
        code = ord(ch)
        # ひらがな -> カタカナ
        if ord("ぁ") <= code <= ord("ゖ"):
            out.append(chr(code + _HIRA_TO_KATA_OFFSET))
        else:
            out.append(ch)
    return "".join(out)

def normalize(text: str) -> str:
    if not text:
        return ""
    t = text.strip()
    # 全角→半角 (記号はNFKCで丸め)
    t = unicodedata.normalize("NFKC", t)
    # ひらがな→カタカナ（synonymsはカナ・漢字・かな表記ゆれ前提）
    t = _hira_to_kata(t)
    # 英数は小文字化
    t = t.lower()
    return t
