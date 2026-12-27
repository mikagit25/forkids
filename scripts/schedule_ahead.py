#!/usr/bin/env python3
"""Schedule-ahead (owner 4.12.2026): keep the next 4 weeks of LONG videos already uploaded to YouTube,
private with publishAt = their slot, like Archive Tales. YouTube Studio then shows the ready queue with dates,
and Content ID checks each video weeks before it goes out.

Slots (UTC), same as the old slot-time crons:
  en  Happy Bear Kids  Sun, Mon, Wed, Fri 18:00
  sd  Sacred Drift     Mon, Wed, Sat 20:00   (classical piano on Wed/Sat via meta publish_dow)
Shorts are not pre-scheduled (SD Shorts keep their 10:00 cron; kids Shorts are paused).

Each run fills the earliest empty slots across both channels, at most --max uploads (default 2: the GCP project
kids-chanel-497308 has 10k units/day shared by EN + SD; SD Shorts use 2 uploads a day). The picking order is
publish_queue.py's own ranking, evaluated as on the slot's date (`publish_queue.py --slot`).
At slot time the old cron sees the slot is taken and publishes nothing; if a slot could not be filled
(quota, empty queue), the old cron publishes as before.
State: data/schedule_ahead.json {queue: {slot_iso: {file, title, youtube_id, uploaded}}}

    python3 scripts/schedule_ahead.py              # fill up to 2 slots
    python3 scripts/schedule_ahead.py --list       # show the plan
    python3 scripts/schedule_ahead.py --dry-run    # which slots would be filled
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "data" / "schedule_ahead.json"
SLOTS = {"en": ({6, 0, 2, 4}, 18), "sd": ({0, 2, 5}, 20)}     # weekday set (Mon=0), hour UTC
HORIZON_DAYS = 28
MIN_LEAD_H = 3          # never schedule a slot that starts in less than 3 h


def load() -> dict:
    try:
        return json.loads(STATE.read_text()) if STATE.exists() else {}
    except Exception:
        return {}


def slots(queue: str, now: datetime):
    days, hour = SLOTS[queue]
    d0 = now.replace(hour=hour, minute=0, second=0, microsecond=0)
    for i in range(HORIZON_DAYS + 1):
        t = d0 + timedelta(days=i)
        if t.weekday() in days and t - now >= timedelta(hours=MIN_LEAD_H):
            yield t.strftime("%Y-%m-%dT%H:%M:%SZ")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=2)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    now = datetime.now(timezone.utc)
    state = load()

    if a.list:
        for q in SLOTS:
            print(f"== {q}")
            for iso in slots(q, now):
                e = state.get(q, {}).get(iso)
                print(f"  {iso}  {e['youtube_id'] + '  ' + e['title'][:80] if e else '— empty —'}")
        return

    todo = sorted((iso, q) for q in SLOTS for iso in slots(q, now) if iso not in state.get(q, {}))
    print(f"[{now:%Y-%m-%d %H:%M}] empty slots in the next {HORIZON_DAYS} days: {len(todo)}; filling up to {a.max}")
    done, skip = 0, set()
    for iso, q in todo:
        if done >= a.max:
            break
        if q in skip:
            continue
        cmd = [sys.executable, str(ROOT / "scripts/publish_queue.py"), "--queue", q, "--type", "long", "--slot", iso]
        if a.dry_run:
            cmd.append("--dry-run")
        print(f"→ {q} {iso}", flush=True)
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        out = r.stdout + r.stderr
        print("\n".join(l for l in out.splitlines() if l.strip().startswith(("Title", "File", "→", "⚠", "slot", "No ", "[stage"))))
        if "quotaExceeded" in out or "exceeded your quota" in out.lower():
            print("quota exceeded — stop for today"); break
        if "slot left empty" in out:      # 27.12.2026: SD Wed/Sat without piano stays empty on purpose - not an error
            print(f"   {q} {iso}: left empty on purpose — next slot")
            continue
        if a.dry_run:
            done += 1
            continue
        if iso in load().get(q, {}):
            done += 1
        elif "No long videos ready" in out or "Queue empty" in out:
            print(f"   {q} queue has nothing ready — skip this channel")
            skip.add(q)
        else:
            print(f"   failed (rc={r.returncode}) — see output above"); break
    # forget slots that are more than 2 days in the past
    st = load()
    for q in st:
        st[q] = {k: v for k, v in st[q].items()
                 if datetime.fromisoformat(k.replace("Z", "+00:00")) > now - timedelta(days=2)}
    if not a.dry_run and STATE.exists():
        STATE.write_text(json.dumps(st, indent=1, ensure_ascii=False))
    print(f"uploaded {done}")


if __name__ == "__main__":
    main()
