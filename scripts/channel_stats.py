#!/usr/bin/env python3
"""Quick channel snapshot (Data API only — the tokens have no Analytics scope): subscribers, total views, long vs Shorts,
views by month of publication, last 20 long videos, top 10. Appends a one-line summary to data/channel_stats.jsonl.

    python3 scripts/channel_stats.py --channel sd      # Sacred Drift (token youtube_token_ar.json)
    python3 scripts/channel_stats.py --channel en      # Happy Bear Kids
Baseline for the Sacred Drift decision (owner 31.12.2026: wait a month, then decide): 31.12.2026.
"""
import argparse
import datetime as dt
import json
import re
from collections import defaultdict
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

ROOT = Path(__file__).resolve().parent.parent
TOKENS = {"sd": "youtube_token_ar.json", "en": "youtube_token.json"}


def dur(v):
    m = re.match(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", v["contentDetails"]["duration"])
    d, h, mi, s = [int(x or 0) for x in m.groups()]
    return d * 1440 + h * 60 + mi + s / 60


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--channel", choices=list(TOKENS), default="sd")
    a = ap.parse_args()
    c = Credentials.from_authorized_user_file(str(ROOT / "credentials" / TOKENS[a.channel]))
    if not c.valid:
        c.refresh(Request())
    y = build("youtube", "v3", credentials=c)
    ch = y.channels().list(part="contentDetails,statistics,snippet", mine=True).execute()["items"][0]
    st = ch["statistics"]
    up = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    ids, tok = [], None
    while True:
        r = y.playlistItems().list(part="contentDetails", playlistId=up, maxResults=50, pageToken=tok).execute()
        ids += [i["contentDetails"]["videoId"] for i in r["items"]]
        tok = r.get("nextPageToken")
        if not tok:
            break
    rows = []
    for k in range(0, len(ids), 50):
        rows += y.videos().list(part="snippet,statistics,status,contentDetails", id=",".join(ids[k:k + 50])).execute()["items"]
    now = dt.datetime.now(dt.timezone.utc)
    V = lambda v: int(v["statistics"].get("viewCount", 0))                      # noqa: E731
    pub = [v for v in rows if v["status"]["privacyStatus"] == "public"]
    short = [v for v in pub if dur(v) <= 3.05 and "#shorts" in v["snippet"]["title"].lower() or dur(v) <= 1.05]
    long = [v for v in pub if v not in short]
    print(f"{ch['snippet']['title']}: {st.get('subscriberCount')} subscribers, {st.get('viewCount')} views, "
          f"{len(pub)} public ({len(long)} long / {len(short)} Shorts)")
    print(f"long views {sum(map(V, long))} | Shorts views {sum(map(V, short))}")
    m = defaultdict(lambda: [0, 0])
    for v in long:
        k = v["snippet"]["publishedAt"][:7]; m[k][0] += 1; m[k][1] += V(v)
    for k in sorted(m):
        print(f"  {k}: {m[k][0]:3} long, {m[k][1]:5} views, avg {m[k][1] / m[k][0]:.1f}")
    recent = [v for v in long if (now - dt.datetime.fromisoformat(v["snippet"]["publishedAt"].replace("Z", "+00:00"))).days <= 30]
    print(f"last 30 days: {len(recent)} long, {sum(map(V, recent))} views")
    for v in sorted(long, key=lambda v: v["snippet"]["publishedAt"], reverse=True)[:20]:
        print(f"  {v['snippet']['publishedAt'][:10]} {V(v):5}  {dur(v):5.0f}m  {v['snippet']['title'][:64]}")
    print("top 10:")
    for v in sorted(long, key=lambda v: -V(v))[:10]:
        print(f"  {v['snippet']['publishedAt'][:10]} {V(v):5}  {v['snippet']['title'][:64]}")
    log = ROOT / "data" / "channel_stats.jsonl"
    with log.open("a") as f:
        f.write(json.dumps({"date": dt.date.today().isoformat(), "channel": a.channel, "subs": int(st.get("subscriberCount", 0)),
                            "views": int(st.get("viewCount", 0)), "public": len(pub), "last30_long": len(recent),
                            "last30_views": sum(map(V, recent))}) + "\n")


if __name__ == "__main__":
    main()
