"""Replace the wrong handle @SacredDrift (someone else's channel, UC43gnMYXiO9IAmB3gw12DSw) with our @Sacred-Drift
in descriptions and localizations of already uploaded Sacred Drift videos (owner 27.12.2026, task B).

videos.update = 50 quota units; the GCP project quota is shared with the EN uploads, so it runs in batches (--max,
default 90/day). Order: scheduled first, then public long videos by views, then Shorts.
The whole snippet (title, description, tags, categoryId, languages) and all localizations are sent back, so nothing
else changes. Old descriptions are logged to data/sd_handle_fix_log.jsonl; done ids in data/sd_handle_fix_done.json.

    python3 scripts/sd_fix_handle.py --dry-run
    python3 scripts/sd_fix_handle.py --max 90
"""
import argparse
import json
import re
import time
from pathlib import Path

from googleapiclient.errors import HttpError

from sd_enable_embed import client, SD_CHANNEL, ROOT

STATE = ROOT / "data" / "sd_handle_fix_done.json"
LOG = ROOT / "data" / "sd_handle_fix_log.jsonl"
OLD = re.compile(r"@SacredDrift\b")          # '#SacredDrift' hashtag is not touched
NEW = "@Sacred-Drift"
SNIP = ("title", "description", "tags", "categoryId", "defaultLanguage", "defaultAudioLanguage")


def fix(s):
    return OLD.sub(NEW, s or "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=90)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    yt = client()
    ch = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]
    assert ch["id"] == SD_CHANNEL, f"token is not Sacred Drift: {ch['id']}"
    up = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    ids, tok = [], None
    while True:
        r = yt.playlistItems().list(part="contentDetails", playlistId=up, maxResults=50, pageToken=tok).execute()
        ids += [i["contentDetails"]["videoId"] for i in r["items"]]
        tok = r.get("nextPageToken")
        if not tok:
            break
    vids = []
    for k in range(0, len(ids), 50):
        vids += yt.videos().list(part="snippet,status,statistics,localizations,contentDetails",
                                 id=",".join(ids[k:k + 50])).execute()["items"]
    done = set(json.loads(STATE.read_text())) if STATE.exists() else set()

    def bad(v):
        if OLD.search(v["snippet"].get("description", "")):
            return True
        return any(OLD.search(l.get("description", "") + l.get("title", "")) for l in (v.get("localizations") or {}).values())

    todo = [v for v in vids if v["id"] not in done and bad(v)
            and (v["status"]["privacyStatus"] == "public" or v["status"].get("publishAt"))]
    rest = [v for v in vids if bad(v) and v not in todo and v["id"] not in done]

    def key(v):
        sched = v["status"]["privacyStatus"] != "public"
        short = "#short" in v["snippet"]["title"].lower()
        return (not sched, short, -int(v["statistics"].get("viewCount", 0)))
    todo.sort(key=key)
    n_s = sum(1 for v in todo if v["status"]["privacyStatus"] != "public")
    print(f"{len(vids)} videos; with @SacredDrift: {len(todo)} public/scheduled ({n_s} scheduled), "
          f"{len(rest)} private/unlisted without date (not touched); this run: {min(a.max, len(todo))} "
          f"= {50 * min(a.max, len(todo))} quota units")
    n = errors = 0
    for v in todo[:a.max]:
        sn = {k: v["snippet"][k] for k in SNIP if k in v["snippet"]}
        sn["description"] = fix(sn.get("description"))
        loc = {lang: {"title": l.get("title", ""), "description": fix(l.get("description"))}
               for lang, l in (v.get("localizations") or {}).items()}
        kind = "sched" if v["status"]["privacyStatus"] != "public" else ("short" if "#short" in sn["title"].lower() else "long")
        if a.dry_run:
            print(f"  {kind:5} {int(v['statistics'].get('viewCount', 0)):5} views  {v['id']}  {sn['title'][:60]}  loc={len(loc)}")
            continue
        body = {"id": v["id"], "snippet": sn}
        parts = "snippet"
        if loc:
            body["localizations"] = loc
            parts = "snippet,localizations"
        with LOG.open("a") as f:
            f.write(json.dumps({"id": v["id"], "t": time.strftime("%Y-%m-%d %H:%M"), "title": sn["title"],
                                "old_description": v["snippet"].get("description", ""),
                                "old_localizations": v.get("localizations") or {}}, ensure_ascii=False) + "\n")
        try:
            yt.videos().update(part=parts, body=body).execute()
        except HttpError as e:
            msg = str(e)
            with LOG.open("a") as f:
                f.write(json.dumps({"id": v["id"], "t": time.strftime("%Y-%m-%d %H:%M"), "error": msg[:500]}) + "\n")
            if "quotaExceeded" in msg or "dailyLimitExceeded" in msg:
                print("quota exceeded — stop for today")
                break
            print(f"  ⚠ {v['id']} failed, skipped: {msg[:160]}")
            errors += 1
            continue
        done.add(v["id"])
        n += 1
        STATE.write_text(json.dumps(sorted(done)))
    if not a.dry_run:
        print(f"fixed {n}; errors {errors}; left {len(todo) - n}")


if __name__ == "__main__":
    main()
