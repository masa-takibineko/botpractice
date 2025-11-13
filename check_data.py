# check_data.py
# 目的: CSVの読み込みとバリデーションが通るかを一発確認するCLI
import sys
from app.data_loader import load_all

def main():
    if len(sys.argv) != 2:
        print("Usage: python check_data.py <data_dir>")
        sys.exit(1)
    data_dir = sys.argv[1]
    data = load_all(data_dir)
    print("OK ✅  CSV loaded successfully.")
    for k, v in data.items():
        print(f"- {k}: {len(v)} rows")

if __name__ == "__main__":
    main()
