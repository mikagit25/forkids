#!/usr/bin/env python3
"""Free disk: delete the final render (build/<slug>.mp4) of Archive Tales episodes that have been on YouTube
for a while (owner 28.12.2026). Everything needed to render again stays: episode.yaml + manifest.json (git),
media/ (downloaded photos), audio/ (narration), build/mix.wav, timeline, subtitles, description, thumbnail.

An episode is cleaned only if build/youtube_id.txt exists and its publish date (build/publish_at.txt, else the
youtube_id.txt file time) is more than --days ago. Episodes with build/keep_render are never touched.
Deleted files are logged to /opt/kids_channel/logs/archive_cleanup.log.

    python cleanup_renders.py --dry-run     # list only
    python cleanup_renders.py               # delete (cron, weekly)
"""
import argparse
import datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG = Path("/opt/kids_channel/logs/archive_cleanup.log")


def published_at(b: Path) -> dt.datetime:
    p = b / "publish_at.txt"
    if p.exists():
        try:
            return dt.datetime.fromisoformat(p.read_text().strip().replace("Z", "+00:00"))
        except ValueError:
            pass
    return dt.datetime.fromtimestamp((b / "youtube_id.txt").stat().st_mtime, dt.timezone.utc)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    now = dt.datetime.now(dt.timezone.utc)
    total = 0
    for b in sorted(ROOT.glob("episodes/*/build")):
        ep = b.parent.name
        if not (b / "youtube_id.txt").exists() or (b / "keep_render").exists():
            continue
        at = published_at(b)
        if (now - at).days < a.days:
            continue
        for mp4 in b.glob("*.mp4"):
            size = mp4.stat().st_size
            total += size
            line = f"{ep:32} public {at:%Y-%m-%d}  {mp4.name}  {size / 2**30:.1f} GB"
            if a.dry_run:
                print("would delete", line)
            else:
                mp4.unlink()
                with LOG.open("a") as f:
                    f.write(f"[{now:%Y-%m-%d %H:%M}] deleted {line}\n")
                print("deleted", line)
    print(f"{'would free' if a.dry_run else 'freed'} {total / 2**30:.1f} GB (renders public > {a.days} days)")


if __name__ == "__main__":
    main()
