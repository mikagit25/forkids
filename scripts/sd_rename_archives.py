"""Give Sacred Drift live-stream archives unique titles (owner 12.12.2026: archives had identical titles
like 'Sacred Sound Healing 🔔 | Sacred Drift' -> looks like repetitive content).
New title: '<theme> — Night Session, Dec 11, 2026 • 10 Hours'. Localized titles: '<localized theme> • 10h • 2026-12-11'.
State: data/sd_archives_renamed.json.  python3 scripts/sd_rename_archives.py [--dry-run] [--max N]"""
import json, re, sys, argparse, datetime
from pathlib import Path
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "data" / "sd_archives_renamed.json"


def dur_parts(iso):
    m = re.match(r"P(?:\d+D)?T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso)
    if not m:
        return 0
    h, mi, s = (int(x or 0) for x in m.groups())
    return h * 60 + mi + s / 60


def dur_text(minutes):
    if minutes < 55:
        return f"{int(round(minutes / 5) * 5)} Minutes", f"{int(round(minutes / 5) * 5)}min"
    h = int(round(minutes / 60))
    return (f"{h} Hour" if h == 1 else f"{h} Hours"), f"{h}h"


def base(title):
    t = re.sub(r"^🔴 LIVE:\s*", "", title)
    return re.sub(r"\s*\|\s*Sacred Drift\s*$", "", t).strip()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--max", type=int, default=60)
    a = ap.parse_args()
    done = json.loads(STATE.read_text()) if STATE.exists() else {}
    yt = build("youtube", "v3", credentials=Credentials.from_authorized_user_file(str(ROOT / "credentials/youtube_token_ar.json")), cache_discovery=False)
    up = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    ids, tok = [], None
    while True:
        r = yt.playlistItems().list(part="contentDetails", playlistId=up, maxResults=50, pageToken=tok).execute()
        ids += [i["contentDetails"]["videoId"] for i in r["items"]]; tok = r.get("nextPageToken")
        if not tok: break
    n = 0
    for i in range(0, len(ids), 50):
        for v in yt.videos().list(part="snippet,status,contentDetails,liveStreamingDetails,localizations", id=",".join(ids[i:i + 50])).execute()["items"]:
            if v["id"] in done or "liveStreamingDetails" not in v or v["status"]["privacyStatus"] != "public":
                continue
            st = v["liveStreamingDetails"].get("actualStartTime")
            mins = dur_parts(v["contentDetails"]["duration"])
            if not st or mins < 5 or "Sacred Drift" not in v["snippet"]["title"]:
                continue
            if n >= a.max: break
            d = datetime.datetime.fromisoformat(st.replace("Z", "+00:00"))
            dl, ds = dur_text(mins)
            sn = v["snippet"]
            new = f"{base(sn['title'])} — Night Session, {d:%b} {d.day}, {d.year} • {dl}"
            locs = v.get("localizations") or {}
            for lang, L in locs.items():
                L["title"] = f"{base(L.get('title', sn['title']))} • {ds} • {d:%Y-%m-%d}"[:100]
            print(v["id"], "|", sn["title"], "->", new)
            n += 1
            if a.dry_run: continue
            body = {"id": v["id"], "snippet": {"title": new[:100], "description": sn.get("description", ""), "categoryId": sn["categoryId"],
                                                "tags": sn.get("tags", []), "defaultLanguage": sn.get("defaultLanguage", "en")}}
            parts = "snippet"
            if locs:
                body["localizations"] = locs; parts = "snippet,localizations"
            yt.videos().update(part=parts, body=body).execute()
            done[v["id"]] = {"old": sn["title"], "new": new}
            STATE.write_text(json.dumps(done, ensure_ascii=False, indent=1))
    print("renamed" if not a.dry_run else "would rename", n)


if __name__ == "__main__":
    main()
