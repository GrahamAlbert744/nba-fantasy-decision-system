"""Build a local copy of the lab dashboard that runs without a claude.ai sign-in.

Purpose : run the page's own code on the exported data in a browser, to catch script errors and
          missing values before uploading. The dashboard runtime (`dash`) and theme are small
          stand-ins, so this checks content and logic, not the published look or loading.
          Date: 2026-12-25.
Inputs  : references/lab_dashboard_page.html, data/outputs/dashboard/*.json
Outputs : data/outputs/dashboard/preview.html (git-ignored). d3 loads from a CDN.
          In the browser, `previewErrors` lists every drawing that failed.
Run     : .venv/Scripts/python scripts/2026-12-25_preview_dashboard_locally.py
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "outputs" / "dashboard"

HEAD = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Lab dashboard preview</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<script src="https://cdn.jsdelivr.net/npm/d3@7.9.0/dist/d3.min.js"></script>
<style>:root{--font-anthropic-sans:system-ui;--font-anthropic-serif:Georgia;--color-fg:#222;
--color-fg-muted:#666;--color-bg:#fff;--color-panel:#fafafa;--color-border-line:#ddd;--color-ok:#287a3c;
--color-warn:#9a6400;--cds-font-size-title:28px;--cds-font-size-heading:18px;--cds-font-size-body:14px;
--cds-font-size-caption:12px;--cds-font-weight-medium:600;--cds-gap-xs:4px;--cds-gap-sm:8px;
--cds-gap-md:16px;--cds-gap-lg:24px;--cds-pad-xs:4px;--cds-pad-sm:8px;--cds-pad-md:12px;--cds-pad-lg:16px;
--cds-radius:8px;--cds-text-secondary:#666;--cds-border:#ccc;--cds-surface-popover:#fff;
--cds-chart-muted:#999;--cds-chart-reference:#bbb}
body{margin:24px}[hidden]{display:none!important}</style>
<script>
const FILES = __FILES__;
window.previewErrors = [];
window.addEventListener('error', (e) => previewErrors.push('script: ' + e.message));
const draws = {}, calcs = {};
window.dash = {
  colors: ['#2a6fbb', '#d9762b', '#3c9a5f', '#8a5cc2', '#b8433f', '#6b7280'],
  calc: (id, c) => { calcs[id] = c; },
  draw: (id, fn) => { draws[id] = fn; },
  setLink: () => {},
  data: (id) => {
    if (calcs[id]) return { status: 'ok', data: calcs[id].fn(...calcs[id].inputs.map((i) => FILES[i])) };
    if (FILES[id]) return { status: 'ok', data: FILES[id] };
    previewErrors.push('no dataset: ' + id);
    return { status: 'error', data: null };
  },
};
function drawAll() {
  document.querySelectorAll('[data-draw]').forEach((el) => {
    const id = el.dataset.draw;
    if (!draws[id]) { previewErrors.push('no drawing: ' + id); return; }
    try { draws[id](el); } catch (e) { previewErrors.push(id + ': ' + e.message); }
  });
}
window.addEventListener('load', () => {
  drawAll();
  document.querySelectorAll('.lab-tab, .lab-award').forEach((b) => b.addEventListener('click', drawAll));
});
</script></head><body>
"""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=DATA / "preview.html")
    args = ap.parse_args()
    files = {p.stem: json.loads(p.read_text(encoding="utf-8"))["rows"]
             for p in sorted(DATA.glob("*.json")) if p.stem != "index_doc"}
    page = (ROOT / "references" / "lab_dashboard_page.html").read_text(encoding="utf-8")
    data = json.dumps(files, ensure_ascii=False).replace("</", "<\\/")
    args.out.write_text(HEAD.replace("__FILES__", data) + page + "</body></html>", encoding="utf-8")
    print(f"wrote {args.out} ({len(files)} datasets)")


if __name__ == "__main__":
    main()
