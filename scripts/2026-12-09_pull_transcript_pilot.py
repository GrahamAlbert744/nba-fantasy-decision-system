"""Transcript pilot: fetch captions for the latest videos from HQE, SROS and 6Man.

Purpose : Phase 1 text track. Can we reliably get transcripts from the home PC, and how
          much player talk do they contain? Date: 2026-12-09.
Inputs  : channel RSS feeds (src/nba_fantasy/text_sources.CHANNELS); youtube-transcript-api.
Outputs : data/raw/youtube/<YYYY-MM-DD>/<channel>/<video_id>.json
          (metadata + snippets [text, start, duration]); data/raw/youtube/manifest.csv
Run     : .venv/Scripts/python scripts/2026-12-09_pull_transcript_pilot.py --per-channel 4 --max-total 10
Rules   : transcripts are copyrighted: they stay in git-ignored data/raw/. Cached videos are
          skipped. Delay between requests. Works from a home IP; cloud IPs get blocked.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import sys
import time
from itertools import zip_longest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nba_fantasy.text_sources import CHANNELS, recent_videos  # noqa: E402

RAW = ROOT / "data" / "raw" / "youtube"
MANIFEST = RAW / "manifest.csv"


def append_manifest(row: dict) -> None:
    new = not MANIFEST.exists()
    with MANIFEST.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--per-channel", type=int, default=4)
    ap.add_argument("--max-total", type=int, default=10)
    ap.add_argument("--delay", type=float, default=2.0)
    args = ap.parse_args()

    from youtube_transcript_api import YouTubeTranscriptApi

    api = YouTubeTranscriptApi()
    today = dt.date.today().isoformat()
    per_channel = [[(name, v) for v in recent_videos(name, cid)[: args.per_channel]]
                   for name, cid in CHANNELS.items()]
    # Interleave (round-robin) so the pilot covers every channel even when capped.
    queue = [item for rnd in zip_longest(*per_channel) for item in rnd if item]
    queue = queue[: args.max_total]

    ok = fail = 0
    for name, v in queue:
        if list(RAW.glob(f"*/{name}/{v.video_id}.json")):
            print(f"cached  {name:5} {v.video_id}")
            continue
        try:
            t = api.fetch(v.video_id, languages=["en", "en-US"])
            snippets = [{"text": s.text, "start": s.start, "duration": s.duration} for s in t]
            status, err = "ok", ""
            ok += 1
        except Exception as exc:
            snippets, status, err = [], "failed", type(exc).__name__
            fail += 1
        out = RAW / today / name
        out.mkdir(parents=True, exist_ok=True)
        payload = {**v.__dict__, "fetched_at": dt.datetime.now().isoformat(timespec="seconds"),
                   "status": status, "error": err,
                   "is_generated": getattr(t, "is_generated", None) if status == "ok" else None,
                   "snippets": snippets}
        text = json.dumps(payload, ensure_ascii=False)
        path = out / f"{v.video_id}.json"
        path.write_text(text, encoding="utf-8")
        words = sum(len(s["text"].split()) for s in snippets)
        append_manifest({"fetched_at": payload["fetched_at"], "channel": name,
                         "video_id": v.video_id, "published": v.published[:10],
                         "status": status, "error": err, "words": words,
                         "file": str(path.relative_to(ROOT)).replace("\\", "/"),
                         "sha256": hashlib.sha256(text.encode()).hexdigest()})
        print(f"{status:7} {name:5} {v.published[:10]} {words:6} words  {v.title}")
        time.sleep(args.delay)
    print(f"\n{ok} ok, {fail} failed")


if __name__ == "__main__":
    main()
