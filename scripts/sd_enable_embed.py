"""Turn embedding on for Sacred Drift videos (owner 9.12.2026: 280 of 316 had embeddable=false).

videos.update costs 50 quota units and the GCP project quota (10k/day) is shared with the EN uploads, so it works in
batches: --max N per run (public long videos with the most views first, then Shorts, then scheduled ones).
State: data/sd_embed_done.json. Safe to re-run; only the `embeddable` flag changes, every other status field is kept.

    python3 scripts/sd_enable_embed.py --dry-run
    python3 scripts/sd_enable_embed.py --max 90
"""
import argparse
import json
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

ROOT = Path(__file__).resolve().parent.parent
TOKEN = ROOT / "credentials" / "youtube_token_ar.json"          # = Sacred Drift (not the old AR kids channel)
SD_CHANNEL = "UCTAAc0Ih4PpwY9agi2tT8Gg"
STATE = ROOT / "data" / "sd_embed_done.json"
KEEP = ("privacyStatus", "publishAt", "license", "publicStatsViewable", "selfDeclaredMadeForKids",
        "containsSyntheticMedia")


def client():
    t = json.loads(TOKEN.read_text())
    c = Credentials(token=t.get("access_token"), refresh_token=t["refresh_token"],
                    token_uri="https://oauth2.googleapis.com/token", client_id=t["client_id"],
                    client_secret=t["client_secret"])
    c.refresh(Request())
    return build("youtube", "v3", credentials=c)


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
        vids += yt.videos().list(part="status,snippet,statistics", id=",".join(ids[k:k + 50])).execute()["items"]
    done = set(json.loads(STATE.read_text())) if STATE.exists() else set()
    todo = [v for v in vids if not v["status"].get("embeddable", True) and v["id"] not in done
            and (v["status"]["privacyStatus"] == "public" or v["status"].get("publishAt"))]

    def key(v):
        short = "#short" in v["snippet"]["title"].lower()
        sched = v["status"]["privacyStatus"] != "public"
        return (sched, short, -int(v["statistics"].get("viewCount", 0)))
    todo.sort(key=key)
    print(f"{len(vids)} videos, {len(todo)} public/scheduled still not embeddable; this run: {min(a.max, len(todo))}")
    n = 0
    for v in todo[:a.max]:
        st = {k: v["status"][k] for k in KEEP if k in v["status"]}
        st["embeddable"] = True
        if a.dry_run:
            print("  would enable", v["id"], v["snippet"]["title"][:60])
            continue
        yt.videos().update(part="status", body={"id": v["id"], "status": st}).execute()
        done.add(v["id"])
        n += 1
        STATE.parent.mkdir(exist_ok=True)
        STATE.write_text(json.dumps(sorted(done)))
    print(f"enabled {n}; left {len(todo) - n}")


if __name__ == "__main__":
    main()
