"""Owner 29.12.2026: bring all Sacred Drift titles in line with the 27.12 rule - no video length and no
'| Sacred Drift' tail in the main title or in any localized title (es/fr/pt/de/ru/ja/... translations).
The same update also replaces the old handle @SacredDrift -> @Sacred-Drift in descriptions (sd_fix_handle.py),
so each video costs one videos.update (50 units). Only public or scheduled (publishAt) videos; private without
a date are left alone. Old values go to data/sd_title_fix_log.jsonl (for rollback).

  python3 scripts/sd_fix_titles.py --dry-run          # list what would change
  python3 scripts/sd_fix_titles.py --max 90           # daily batch (cron #SD-TITLE-FIX-291226#)
"""
import argparse
import json
import re
import time

from googleapiclient.errors import HttpError

from sd_enable_embed import client, SD_CHANNEL, ROOT
from title_clean import strip_duration, strip_channel
from sd_fix_handle import fix as fix_handle

EN_CHANNEL = "UCIOerrKr02oTAAk2_oOg0Xg"   # Happy Bear Kids (owner 29.12: same cleanup «там где осталось»)
KIDS_NAME = re.compile(r"\s*(?:[|•—–\-]\s*)?(?:🐻\s*)?(?:Happy Bear Kids|هابي بير كيدز|هابي بير|Urso Feliz Kids|Urso Feliz para Crianças|Oso Feliz Kids|Beruang Bahagia Kids)\s*(?=#|$)", re.I)
STATE = LOG = None
CH = "sd"
SNIP = ("title", "description", "tags", "categoryId", "defaultLanguage", "defaultAudioLanguage")


def clean(t: str) -> str:
    t = strip_duration(strip_channel(strip_duration((t or "").strip())))
    if CH == "en":
        t = re.sub(r"\s*[|•—–\-]\s*(?:Niños |Kids O |Kids )?(?:Oso|Urso) [Ff]eliz\s*(?=#|$)", " ", t)   # bare translated name, only as its own segment
        t = strip_duration(KIDS_NAME.sub(" ", t).strip())
    return t[:100]


def add_vol(t: str, n: int) -> str:
    """Videos that differed only by length would get the same title -> ' — Vol. 2', ' — Vol. 3' (before '#Shorts')."""
    if n < 2:
        return t
    m = re.search(r"\s*#shorts\b.*$", t, flags=re.I)
    head, tail = (t[:m.start()], " " + m.group(0).strip()) if m else (t, "")
    return (head.rstrip() + f" — Vol. {n}")[:100 - len(tail)] + tail


def new_values(v, vol=1):
    sn = {k: v["snippet"][k] for k in SNIP if k in v["snippet"]}
    sn["title"] = add_vol(clean(sn["title"]) or sn["title"], vol)
    fh = fix_handle if CH == "sd" else (lambda d: d or "")
    sn["description"] = fh(sn.get("description"))
    loc = {}
    for lang, l in (v.get("localizations") or {}).items():
        lt = clean(l.get("title", "")) or l.get("title", "")
        loc[lang] = {"title": add_vol(lt, vol) if lt != l.get("title", "") or vol > 1 else lt,
                     "description": fh(l.get("description"))}
    return sn, loc


def changed(v, sn, loc):
    if sn["title"] != v["snippet"]["title"] or (sn["description"] or "") != (v["snippet"].get("description") or ""):
        return True
    old = v.get("localizations") or {}
    return any(loc[k]["title"] != old[k].get("title", "") or loc[k]["description"] != old[k].get("description", "") for k in loc)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=90)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--out", help="dry-run: write all old->new titles here (tsv)")
    ap.add_argument("--channel", choices=["sd", "en"], default="sd")
    ap.add_argument("--after-sd", action="store_true", help="en: do nothing while Sacred Drift still has videos to fix (shared quota)")
    a = ap.parse_args()
    global CH, STATE, LOG
    CH = a.channel
    STATE = ROOT / "data" / f"{CH}_title_fix_done.json"
    LOG = ROOT / "data" / f"{CH}_title_fix_log.jsonl"
    if a.after_sd:
        last = (ROOT / "logs" / "sd_title_fix.log")
        tail = last.read_text().strip().splitlines()[-1:] if last.exists() else []
        if not tail or "left 0" not in tail[0]:
            print(time.strftime("%Y-%m-%d %H:%M"), "Sacred Drift not finished yet — skip (shared quota)")
            return
    if CH == "sd":
        yt = client()
        want = SD_CHANNEL
    else:
        from backfill_playlists import get_service
        yt = get_service("en")
        want = EN_CHANNEL
    ch = yt.channels().list(part="id,contentDetails", mine=True).execute()["items"][0]
    assert ch["id"] == want, f"token is for {ch['id']}, expected {want}"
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
        vids += yt.videos().list(part="snippet,status,statistics,localizations", id=",".join(ids[k:k + 50])).execute()["items"]
    done = set(json.loads(STATE.read_text())) if STATE.exists() else set()
    # number the videos whose cleaned titles collide (oldest keeps the plain title)
    visible = [v for v in vids if v["status"]["privacyStatus"] == "public" or v["status"].get("publishAt")]
    groups = {}
    for v in sorted(visible, key=lambda v: v["status"].get("publishAt") or v["snippet"]["publishedAt"]):
        groups.setdefault(clean(v["snippet"]["title"]).lower(), []).append(v["id"])
    vol = {vid: i + 1 for g in groups.values() if len(g) > 1 for i, vid in enumerate(g)}
    todo, skipped = [], 0
    for v in vids:
        sn, loc = new_values(v, vol.get(v["id"], 1))
        if v["id"] in done or not changed(v, sn, loc):
            continue
        if v["status"]["privacyStatus"] != "public" and not v["status"].get("publishAt"):
            skipped += 1
            continue
        todo.append((v, sn, loc))
    todo.sort(key=lambda x: (x[0]["status"]["privacyStatus"] == "public", -int(x[0]["statistics"].get("viewCount", 0))))
    print(f"{len(vids)} videos; to fix: {len(todo)} public/scheduled; {skipped} private without date (not touched); "
          f"this run: {min(a.max, len(todo))} = {50 * min(a.max, len(todo))} quota units")
    if a.dry_run:
        rows = []
        for v, sn, loc in todo:
            if sn["title"] != v["snippet"]["title"]:
                rows.append(f"{v['id']}\tMAIN\t{v['snippet']['title']}\t{sn['title']}")
            for lang, l in loc.items():
                o = v["localizations"][lang].get("title", "")
                if l["title"] != o:
                    rows.append(f"{v['id']}\t{lang}\t{o}\t{l['title']}")
        if a.out:
            open(a.out, "w").write("\n".join(rows) + "\n")
        print(f"{len(rows)} title changes" + (f" -> {a.out}" if a.out else ""))
        return
    n = errors = 0
    for v, sn, loc in todo[:a.max]:
        body = {"id": v["id"], "snippet": sn}
        parts = "snippet"
        if loc:
            body["localizations"] = loc
            parts = "snippet,localizations"
        with LOG.open("a") as f:
            f.write(json.dumps({"id": v["id"], "t": time.strftime("%Y-%m-%d %H:%M"), "old_title": v["snippet"]["title"],
                                "new_title": sn["title"], "old_description": v["snippet"].get("description", ""),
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
    print(f"fixed {n}; errors {errors}; left {len(todo) - n}")


if __name__ == "__main__":
    main()
