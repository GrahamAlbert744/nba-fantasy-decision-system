"""Wrap the lab dashboard page as the JSON document the dashboard stores ({"text": ...}).

Purpose : the dashboard keeps its page in the document files/index.html as {"text": html};
          this writes that object to a file so it can be uploaded as is, never retyped.
          Date: 2026-12-19.
Inputs  : references/lab_dashboard_page.html (or --page)
Outputs : data/outputs/dashboard/index_doc.json (git-ignored)
Run     : .venv/Scripts/python scripts/2026-12-19_page_to_db_json.py
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--page", type=Path, default=ROOT / "references" / "lab_dashboard_page.html")
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "outputs" / "dashboard" / "index_doc.json")
    args = ap.parse_args()
    text = args.page.read_text(encoding="utf-8").replace("\r\n", "\n")
    args.out.write_text(json.dumps({"text": text}, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {args.out} ({len(text)} characters)")


if __name__ == "__main__":
    main()
