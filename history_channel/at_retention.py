#!/usr/bin/env python3
"""Archive Tales: audience retention per published video (YouTube Analytics, read-only).

Needs youtube_token_analytics.json (python auth_archive_tales.py link --analytics, then code --analytics "<url>").

    python at_retention.py                 # table: length, views, avg view duration, avg % viewed, 30 s / 1 min / middle / end kept
    python at_retention.py --curves        # + where the steepest drops are (minute:second), per video

Writes data/retention.json (full curves) for later comparison.
"""
import json
import sys
from datetime import date
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

HERE = Path(__file__).resolve().parent
TOK = HERE / "youtube_token_analytics.json"


def iso_dur(s):
    import re
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", s or "")
    h, mi, se = (int(x or 0) for x in m.groups()) if m else (0, 0, 0)
    return h * 3600 + mi * 60 + se


def main():
    creds = Credentials.from_authorized_user_file(str(TOK))
    if not creds.valid:
        creds.refresh(Request())
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    ya = build("youtubeAnalytics", "v2", credentials=creds, cache_discovery=False)
    ch = yt.channels().list(part="contentDetails,snippet", mine=True).execute()["items"][0]
    uploads = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    ids, tok = [], None
    while True:
        r = yt.playlistItems().list(part="contentDetails", playlistId=uploads, maxResults=50, pageToken=tok).execute()
        ids += [i["contentDetails"]["videoId"] for i in r["items"]]
        tok = r.get("nextPageToken")
        if not tok:
            break
    vids = []
    for k in range(0, len(ids), 50):
        r = yt.videos().list(part="snippet,contentDetails,status", id=",".join(ids[k:k + 50])).execute()
        vids += [v for v in r["items"] if v["status"]["privacyStatus"] == "public"]
    end = date.today().isoformat()
    out, rows = {}, []
    for v in vids:
        vid, dur = v["id"], iso_dur(v["contentDetails"].get("duration"))
        if dur <= 60:
            continue   # Shorts
        s = ya.reports().query(ids="channel==MINE", startDate="2026-01-01", endDate=end,
                               metrics="views,averageViewDuration,averageViewPercentage",
                               filters=f"video=={vid}").execute().get("rows") or [[0, 0, 0]]
        views, avd, avp = s[0]
        c = ya.reports().query(ids="channel==MINE", startDate="2026-01-01", endDate=end, dimensions="elapsedVideoTimeRatio",
                               metrics="audienceWatchRatio,relativeRetentionPerformance",
                               filters=f"video=={vid};audienceType==ORGANIC").execute().get("rows") or []
        out[vid] = {"title": v["snippet"]["title"], "published": v["snippet"]["publishedAt"][:10], "dur": dur,
                    "views": views, "avd": avd, "avp": avp, "curve": c}

        def at(sec):
            if not c:
                return None
            ratio = min(sec / dur, 1.0)
            return min(c, key=lambda r: abs(r[0] - ratio))[1]
        rows.append((v["snippet"]["publishedAt"][:10], dur, views, avd, avp, at(30), at(60), at(dur / 2), at(dur * 0.97),
                     v["snippet"]["title"][:60], vid))
    (HERE / "data").mkdir(exist_ok=True)
    (HERE / "data" / "retention.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    rows.sort()
    f = lambda x: "  -  " if x is None else f"{x * 100:4.0f}%"
    print(f"{'published':10} {'len':>5} {'views':>6} {'avd':>5} {'avg%':>5} {'30s':>5} {'1min':>5} {'mid':>5} {'end':>5}  title")
    for p, dur, views, avd, avp, a30, a60, mid, e, t, vid in rows:
        print(f"{p:10} {dur // 60:3d}:{dur % 60:02d} {views:6d} {avd // 60:2d}:{avd % 60:02d} {avp:4.0f}% {f(a30)} {f(a60)} {f(mid)} {f(e)}  {t}")
    if "--curves" in sys.argv:
        for vid, d in out.items():
            c = d["curve"]
            if len(c) < 3:
                continue
            drops = sorted(((c[i][1] - c[i + 1][1], c[i + 1][0]) for i in range(len(c) - 1)), reverse=True)[:4]
            pts = ", ".join(f"{int(r * d['dur']) // 60}:{int(r * d['dur']) % 60:02d} (-{dd * 100:.0f}%)" for dd, r in drops if dd > 0)
            print(f"\n{d['title'][:70]}\n   steepest drops: {pts}")


if __name__ == "__main__":
    main()
