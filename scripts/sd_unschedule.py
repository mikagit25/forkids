"""Remove publishAt from scheduled Sacred Drift videos (they stay PRIVATE, nothing is deleted) and free their slots in
data/schedule_ahead.json (owner 27.12.2026, task C: Wed + Sat = piano only; meditations scheduled on those days come off).

Default selection: scheduled videos whose publishAt falls on Wed/Sat and whose title is not piano/classical.
--ids X,Y to pick explicitly. videos.update = 50 units each. Log: data/sd_unschedule_log.jsonl.

    python3 scripts/sd_unschedule.py --dry-run
    python3 scripts/sd_unschedule.py
"""
import argparse
import json
import time
from datetime import datetime

from sd_enable_embed import client, SD_CHANNEL, ROOT

SCHED = ROOT / "data" / "schedule_ahead.json"
LOG = ROOT / "data" / "sd_unschedule_log.jsonl"
KEEP = ("embeddable", "license", "publicStatsViewable", "selfDeclaredMadeForKids", "containsSyntheticMedia")
PIANO = ("piano", "bach", "chopin", "satie", "debussy", "mozart", "beethoven", "schumann", "tchaikovsky")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--ids", default="")
    a = ap.parse_args()
    sch = json.loads(SCHED.read_text()) if SCHED.exists() else {}
    sd = sch.get("sd", {})
    yt = client()
    assert yt.channels().list(part="id", mine=True).execute()["items"][0]["id"] == SD_CHANNEL
    ids = [s["youtube_id"] for s in sd.values() if s.get("youtube_id")]
    vids = yt.videos().list(part="snippet,status", id=",".join(ids)).execute()["items"] if ids else []
    want = set(filter(None, a.ids.split(",")))
    todo = []
    for v in vids:
        pa = v["status"].get("publishAt")
        if not pa:
            continue
        dow = datetime.fromisoformat(pa.replace("Z", "+00:00")).weekday()
        t = v["snippet"]["title"]
        is_piano = any(k in t.lower() for k in PIANO) and "ambient piano" not in t.lower()
        if (want and v["id"] in want) or (not want and dow in (2, 5) and not is_piano):
            todo.append((pa, v))
    todo.sort(key=lambda x: x[0])
    print(f"{len(todo)} scheduled SD videos to unschedule (stay private) = {50 * len(todo)} quota units")
    for pa, v in todo:
        print(f"  {pa[:16]} {datetime.fromisoformat(pa.replace('Z', '+00:00')):%a}  {v['id']}  {v['snippet']['title'][:70]}")
        if a.dry_run:
            continue
        st = {k: v["status"][k] for k in KEEP if k in v["status"]}
        st["privacyStatus"] = "private"
        with LOG.open("a") as f:
            f.write(json.dumps({"id": v["id"], "t": time.strftime("%Y-%m-%d %H:%M"), "title": v["snippet"]["title"],
                                "old_publishAt": pa}, ensure_ascii=False) + "\n")
        yt.videos().update(part="status", body={"id": v["id"], "status": st}).execute()
        for slot, s in list(sd.items()):
            if s.get("youtube_id") == v["id"]:
                del sd[slot]
        SCHED.write_text(json.dumps(sch, indent=1, ensure_ascii=False))
    if not a.dry_run:
        print("done; slots freed in schedule_ahead.json")


if __name__ == "__main__":
    main()
