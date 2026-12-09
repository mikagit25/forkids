#!/usr/bin/env python3
"""Cron (every 30 min): Archive Tales long episodes go to YouTube as soon as they are finished.

1. upload: an episode whose final render + publish step are done (build/<slug>.mp4, description.txt, thumbnail.jpg,
   subtitles.en.srt; description newer than the video) and that has no build/youtube_id.txt yet is uploaded PRIVATE,
   scheduled for the next free slot (every other day, 18:00 UTC — publish.next_slot). The owner turns it into a
   Premiere in YouTube Studio when it is its turn. At most one upload per run (shared API quota).
1b. series "100 Years Ago" (`series: 100-years-ago` in episode.yaml): one episode per 10-day period (1-10, 11-20,
   21-end; owner 24.11.2026), uploaded straight to PUBLIC after 15:00 UTC on the period's start day 100 years on
   (`period_start:`), at most one per 6 days; they do not take a long-video slot.
   The owner does not review these (decision 23.11.2026).
2. check: if a scheduled time has passed by more than 2 hours and the video is still private (no Premiere was set
   and YouTube did not publish it), it is made public — so a forgotten Premiere never leaves a slot empty.

Skips episodes that are still being worked on (a run.py process for that episode is alive) and the ones listed in
SKIP or marked with build/no_auto_upload.  Log: /opt/kids_channel/logs/archive_upload.log
    python auto_upload.py            # do it
    python auto_upload.py --dry-run  # only print what would happen
"""
import datetime as dt
import subprocess
import sys
from pathlib import Path

import yaml

from pipeline import publish, research

ROOT = Path(__file__).resolve().parent
SKIP = {"1918-flu"}            # auto-picked comparison version, never uploaded
DRY = "--dry-run" in sys.argv


def log(msg):
    print(f"[{dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M}] {msg}", flush=True)


def load(ep_dir):
    ep = yaml.safe_load((ep_dir / "episode.yaml").read_text())
    return {**yaml.safe_load((ROOT / "channel.yaml").read_text()), **ep}


def busy(slug):
    out = subprocess.run(["pgrep", "-af", f"run.py episodes/{slug}"], capture_output=True, text=True).stdout
    return any("python" in l and "pgrep" not in l for l in out.splitlines())


def ready(ep_dir, ep):
    b = ep_dir / "build"
    mp4 = b / f"{ep['slug']}.mp4"
    need = [mp4, b / "description.txt", b / "thumbnail.jpg", b / "subtitles.en.srt"]
    if ep_dir.name in SKIP or (b / "no_auto_upload").exists() or (b / "youtube_id.txt").exists():
        return False
    if not all(f.exists() for f in need):
        return False
    age = dt.datetime.now().timestamp() - mp4.stat().st_mtime
    return age > 300 and (b / "description.txt").stat().st_mtime >= mp4.stat().st_mtime and not busy(ep_dir.name)


WEEKLY = "100-years-ago"


def weekly_due(eps, ep=None):
    """24.11.2026 owner: "100 Years Ago" goes out per 10-day period (1-10, 11-20, 21-end), not weekly.
    Due after 15:00 UTC on/after the period's start day 100 years on (episode.yaml `period_start: 1926-12-11`;
    without it: the 1st, 11th or 21st of the month), and no series episode uploaded in the last 6 days."""
    now = dt.datetime.now(dt.timezone.utc)
    if now.hour < 15:
        return False
    ps = (ep or {}).get("period_start")
    if ps:
        d = dt.date.fromisoformat(str(ps))
        if now.date() < d.replace(year=d.year + 100):
            return False
    elif now.day not in (1, 11, 21):
        return False
    for p in eps:
        f = p / "build" / "uploaded_at.txt"
        if f.exists() and now - dt.datetime.fromisoformat(f.read_text().strip()) < dt.timedelta(days=6):
            return False
    return True


def playlist(p, e, vid):
    try:
        got = publish.add_to_playlists(publish.youtube_client(e, str(ROOT / "client_secret.json")), e, vid)
        if got:
            log(f"{p.name}: added to playlist(s) {', '.join(got)}")
    except Exception as ex:                      # a playlist failure must never undo or repeat an upload
        log(f"!! {p.name}: playlist add failed: {ex}")


def series_publish_at(ep):
    """period_start 100 years on, 15:00 UTC (owner 24.11); None if that moment is less than 30 min away."""
    ps = ep.get("period_start")
    if not ps:
        return None
    d = dt.date.fromisoformat(str(ps))
    at = dt.datetime(d.year + 100, d.month, d.day, 15, 0, tzinfo=dt.timezone.utc)
    if at < dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=30):
        return None
    return at.strftime("%Y-%m-%dT%H:%M:%SZ")


def main():
    import fcntl
    global _lock                     # one run at a time: a 2 GB upload can outlast the 30-min cron interval
    _lock = open("/tmp/archive_auto_upload.lock", "w")      # (2.12.2026: the 22:15 run started a duplicate)
    try:
        fcntl.flock(_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        log("previous run still uploading, skip")
        return
    research.load_env()
    eps = sorted(p for p in (ROOT / "episodes").iterdir() if (p / "episode.yaml").exists())
    allep = [(p, load(p)) for p in eps]
    # 1b. "100 Years Ago": owner 9.12.2026 - upload as soon as it is finished (like every episode), PRIVATE with
    #     publishAt = the period's start day 100 years on, 15:00 UTC; so it is visible in Studio with its date.
    wk = [(p, e) for p, e in allep if e.get("series") == WEEKLY]
    wready = sorted([(p, e) for p, e in wk if ready(p, e)], key=lambda t: (str(t[1].get("period_start", "")), t[0].name))
    if wready:
        p, e = wready[0]
        at = series_publish_at(e)
        if DRY:
            log(f"would upload series episode {p.name} -> publishAt {at or 'public now'}")
        else:
            log(f"uploading series episode {p.name} -> publishAt {at or 'public now'}")
            vid = publish.upload(p, e, client_secret=str(ROOT / "client_secret.json"),
                                 publish_at=at, public=at is None)
            (p / "build" / "uploaded_at.txt").write_text(dt.datetime.now(dt.timezone.utc).isoformat() + "\n")
            log(f"{p.name} -> https://youtu.be/{vid}  publishAt {at or 'public now'}")
            playlist(p, e, vid)
        return                                   # one upload per run
    # 1. upload finished long episodes (oldest render first)
    todo = sorted([(p, e) for p, e in allep if e.get("series") != WEEKLY and ready(p, e)],
                  key=lambda t: (t[0] / "build" / f"{t[1]['slug']}.mp4").stat().st_mtime)
    if todo:
        p, e = todo[0]
        if DRY:
            log(f"would upload {p.name} -> slot {publish.next_slot(ROOT)}")
        else:
            log(f"uploading {p.name}")
            want = p / "build" / "want_slot.txt"           # replacement of an earlier upload (replace_upload.py)
            at = want.read_text().strip() if want.exists() else None
            if at and dt.datetime.fromisoformat(at.replace("Z", "+00:00")) < dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=30):
                at = None                                  # that slot has passed -> next free slot
            vid = publish.upload(p, e, client_secret=str(ROOT / "client_secret.json"), publish_at=at)
            want.unlink(missing_ok=True)
            log(f"{p.name} -> https://youtu.be/{vid}  publishAt {(p / 'build' / 'publish_at.txt').read_text().strip()}")
            playlist(p, e, vid)
            if e.get("age_restrict"):       # owner 5.12.2026: explicit archive images -> owner sets 18+ in Studio
                log(f"!! {p.name}: age_restrict -> set 'Restrict to viewers over 18' in YouTube Studio "
                    f"(https://studio.youtube.com/video/{vid}/edit) before the Premiere")
                (p / "build" / "SET_18_PLUS.txt").write_text(f"https://studio.youtube.com/video/{vid}/edit\n")
    # 2. scheduled time passed but still private -> publish
    now = dt.datetime.now(dt.timezone.utc)
    late = []
    for p in eps:
        b = p / "build"
        if (b / "youtube_id.txt").exists() and (b / "publish_at.txt").exists():
            at = dt.datetime.fromisoformat((b / "publish_at.txt").read_text().strip().replace("Z", "+00:00"))
            if now - at > dt.timedelta(hours=2) and not (b / "published_ok").exists():
                late.append((p, (b / "youtube_id.txt").read_text().strip()))
    if not late:
        return
    yt = publish.youtube_client(load(late[0][0]), str(ROOT / "client_secret.json"))
    for p, vid in late:
        items = yt.videos().list(part="status", id=vid).execute().get("items", [])
        if not items:
            log(f"!! {p.name}: video {vid} not found on the channel")
            continue
        st = items[0]["status"]
        if st.get("privacyStatus") == "public":
            (p / "build" / "published_ok").write_text(now.isoformat() + "\n")
            continue
        if st.get("publishAt"):          # owner moved it to a later date / premiere is still ahead
            continue
        if DRY:
            log(f"would publish {p.name} ({vid}): still {st.get('privacyStatus')} after its slot")
            continue
        yt.videos().update(part="status", body={"id": vid, "status": {
            "privacyStatus": "public", "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": st.get("containsSyntheticMedia", False)}}).execute()
        (p / "build" / "published_ok").write_text(now.isoformat() + " (made public by auto_upload)\n")
        log(f"{p.name} ({vid}) was still {st.get('privacyStatus')} after its slot -> made public")


if __name__ == "__main__":
    main()
