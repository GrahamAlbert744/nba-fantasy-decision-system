"""Syntax-check the <script> blocks of a dashboard page with Node, before publishing.

Purpose : the dashboard page can only really run in the browser, so this catches JavaScript
          syntax errors early. Date: 2026-12-14.
Inputs  : an HTML page (default references/lab_dashboard_page.html); `node` on PATH.
Outputs : prints OK or Node's error for each script block; exit code 1 on any error.
Run     : .venv/Scripts/python scripts/2026-12-14_check_dashboard_js.py [--page PATH]
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--page", type=Path, default=ROOT / "references" / "lab_dashboard_page.html")
    args = ap.parse_args()
    html = args.page.read_text(encoding="utf-8")
    blocks = re.findall(r"<script>(.*?)</script>", html, flags=re.S)
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        for i, js in enumerate(blocks, 1):
            f = Path(tmp) / f"block{i}.js"
            f.write_text(js, encoding="utf-8")
            r = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True)
            print(f"script {i}: {'OK' if r.returncode == 0 else 'ERROR'}")
            if r.returncode:
                bad += 1
                print(r.stderr)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
