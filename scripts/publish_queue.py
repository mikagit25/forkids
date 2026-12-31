#!/usr/bin/env python3
"""
Publish videos from the output/queue/ directory to YouTube.

Reads meta_*.yaml sidecar files for full metadata (title, tags, upload_day,
upload_time). Falls back to weekly_plan.yaml matching if no sidecar found.

Usage:
    python3 publish_queue.py                  # upload 1 of any type
    python3 publish_queue.py --type short     # upload shorts only
    python3 publish_queue.py --type long      # upload long videos only
    python3 publish_queue.py --dry-run        # show what would be uploaded
    python3 publish_queue.py --limit 2        # upload at most N videos

Content split strategy (6 uploads/day within 10k quota):
    --type long  at 09:00 and 13:00  → 2 long videos/day
    --type short at 11:00, 15:00, 17:00, 19:00 → 4 shorts/day
"""

import argparse
import os
import shutil
import subprocess
import sys
import re
import yaml
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUEUE_DIR    = ROOT / "output" / "queue"
QUEUE_AR_DIR = ROOT / "output" / "queue_ar"
QUEUE_ID_DIR = ROOT / "output" / "queue_id"   # Classical Night Relax (@ClassicalNightRelax)
QUEUE_SD_DIR = ROOT / "sacred_drift" / "output" / "queue"  # Sacred Drift (@Sacred-Drift)
UPLOADED_DIR = ROOT / "uploaded"
PLAN_PATH    = ROOT / "config" / "weekly_plan.yaml"

QUEUE_DIRS = {
    "en": QUEUE_DIR,
    "ar": QUEUE_AR_DIR,
    "id": QUEUE_ID_DIR,
    "sd": QUEUE_SD_DIR,
}

DAY_OFFSETS = {
    "monday": 0, "tuesday": 1, "wednesday": 2,
    "thursday": 3, "friday": 4, "saturday": 5,
}

# Sacred Drift: 7-day compilation rotation
# weekday() → 0=Mon … 6=Sun
# Classical music removed (Content ID risk from Musopen recordings).
# Monday now uses procedural deep_sleep; Saturday uses rain instead of jazz.
# v2.3 (trends analysis, Oct 2026) — mirrors program() in make_sd_video.py
SD_HOLD_THEMES = {"crown_chakra": "2027-02-01"}   # file-name pattern -> not before this date (slot date)
SD_LONG_MIN_MINUTES = 20   # SD long slot: nothing shorter
SD_PIANO_DOWS = {2, 5}   # 27.12.2026: Wed + Sat = classical piano only (empty slot if none ready)
SD_DOW_THEME = {
    0: "nature",   # Monday    — Thunderstorm for sleep, 8 h dark screen
    1: "healing",  # Tuesday   — Frequency (432/528/777/963…), 3 h mandala
    2: "sacred",   # Wednesday — Tibetan bowls for overthinking/stress, 3 h
    3: "healing",  # Thursday  — Theta binaural beats for study, 3 h
    4: "nature",   # Friday    — Rain in a setting (tin roof, tent, car, fireplace), 3 h
    5: "cosmic",   # Saturday  — Deep space sleep, 3 h
    6: "sleep",    # Sunday    — Sacred Drift Sleep #NN, 10 h dark screen
}
# Theme → which sd_comp_* categories to prioritise today
# All content is procedurally generated — no classical music (Content ID risk).
SD_DOW_COMP_CATS: dict[str, list[str]] = {
    "sleep":   ["deep_sleep"],
    "healing": ["solfeggio", "chakra_journey", "heart_chakra", "crown_chakra",
                "root_chakra", "third_eye", "complete_chakra", "healing_reiki"],
    "nature":  ["rain_water", "forest_nature", "desert_mountain"],
    "sacred":  ["tibetan_bowls", "zen_mantra", "healing_reiki", "sacred_sounds"],
    "morning": ["morning_yoga", "awakening_journey"],
    "cosmic":  ["cosmic_space", "awakening_journey"],
}


def load_plan() -> list:
    if not PLAN_PATH.exists():
        return []
    with open(PLAN_PATH) as f:
        return yaml.safe_load(f).get("videos", [])


def load_sidecar(mp4_path: Path) -> dict | None:
    meta_path = mp4_path.parent / f"meta_{mp4_path.stem}.yaml"
    if meta_path.exists():
        with open(meta_path) as f:
            return yaml.safe_load(f)
    return None


def match_metadata(filename: str, plan: list) -> dict:
    """Fallback: find best matching plan entry for a queue file by type+theme."""
    parts = filename.replace(".mp4", "").split("_")
    video_type = parts[0] if parts else "dance"
    theme = parts[1] if len(parts) > 1 else "animals"

    for entry in plan:
        if (entry.get("video_type") == video_type and
                entry.get("theme", "animals") == theme):
            return entry

    return {
        "title": f"Happy Bear Kids — {theme.capitalize()} {video_type.capitalize()}",
        "status": "unlisted",
        "tags": ["kids", "children", theme, video_type],
        "video_type": video_type,
        "theme": theme,
    }


def calc_publish_at(upload_day: str, upload_time: str) -> str | None:
    """
    Calculate UTC ISO 8601 publishAt for the next occurrence of upload_day.

    The weekly plan runs Mon-Sat. We treat the current week as starting on
    the most recent Sunday and map Mon=+1 day, Tue=+2, ... Sat=+6.
    If the calculated time is already past, push to next week.
    """
    day_offset = DAY_OFFSETS.get(upload_day.lower())
    if day_offset is None:
        return None

    now = datetime.now(timezone.utc)
    # Find the most recent Sunday (weekday 6) at 00:00 UTC
    days_since_sunday = (now.weekday() + 1) % 7  # Mon=1..Sun=0
    last_sunday = now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=days_since_sunday)

    # Parse time (HH:MM)
    h, m = int(upload_time[:2]), int(upload_time[3:5])
    publish_dt = last_sunday + timedelta(days=day_offset + 1, hours=h, minutes=m)

    # If already past, schedule for next week
    if publish_dt <= now:
        publish_dt += timedelta(weeks=1)

    return publish_dt.strftime("%Y-%m-%dT%H:%M:%SZ")


STAGE_CHECK_CHANNELS = {"id", "sd"}  # channels where staged copyright check is mandatory


def upload_video(mp4_path: Path, metadata: dict, schedule: bool = True,
                 dry_run: bool = False, channel: str = "en") -> bool:
    from title_clean import strip_duration, strip_channel   # owner 27.12.2026: no length in titles on any channel
    title       = strip_duration(strip_channel(strip_duration(metadata.get("title", mp4_path.stem))))  # 29.12: no '| Sacred Drift' tail
    theme       = metadata.get("theme", "animals")
    video_type  = metadata.get("video_type", "dance")
    tags        = metadata.get("tags", [])
    tags_str    = ",".join(str(t) for t in tags) if tags else ""
    description = metadata.get("description", "")

    publish_at = metadata.get("_publish_at")
    if schedule and not publish_at:
        upload_day  = metadata.get("upload_day", "")
        upload_time = metadata.get("upload_time", "09:00")
        if upload_day:
            publish_at = calc_publish_at(upload_day, upload_time)

    status_label = f"scheduled {publish_at}" if publish_at else metadata.get("status", "public")

    print(f"\n  File:   {mp4_path.name}")
    print(f"  Title:  {title}")
    print(f"  Status: {status_label}")

    if dry_run:
        print(f"  [DRY RUN] would upload")
        return True

    language = metadata.get("language", "en")

    made_for_kids = metadata.get("made_for_kids", channel not in ("id", "sd"))
    cmd = [
        sys.executable,
        str(ROOT / "scripts" / "upload_youtube.py"),
        "--file",         str(mp4_path),
        "--title",        title,
        "--video-type",   video_type,
        "--theme",        theme,
        "--status",       "private" if publish_at else metadata.get("status", "public"),
        "--language",     language,
        "--channel",      channel,
        "--made-for-kids", "true" if made_for_kids else "false",
    ]

    if tags_str:
        cmd += ["--tags", tags_str]

    # Write description to a temp file to avoid subprocess arg encoding issues
    # (long descriptions with emojis/apostrophes corrupt the JSON body when passed as CLI args)
    desc_tmp = None
    if description:
        import tempfile
        desc_tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".txt",
                                               delete=False, encoding="utf-8")
        desc_tmp.write(description)
        desc_tmp.close()
        cmd += ["--description-file", desc_tmp.name]

    thumb_path = mp4_path.parent / f"thumb_{mp4_path.stem}.png"
    if thumb_path.exists():
        cmd += ["--thumbnail", str(thumb_path)]
        print(f"  Thumb:  {thumb_path.name}")

    if publish_at:
        cmd += ["--publish-at", publish_at]

    # Tell upload_youtube.py where to write the video ID after upload
    meta_path = mp4_path.parent / f"meta_{mp4_path.stem}.yaml"
    if meta_path.exists():
        cmd += ["--meta-path", str(meta_path)]

    if channel in STAGE_CHECK_CHANNELS:
        cmd += ["--stage-check"]
        print(f"  [stage-check] will wait ~5 min for YouTube copyright scan")

    result = subprocess.run(cmd, capture_output=False)

    if desc_tmp:
        import os as _os
        try:
            _os.unlink(desc_tmp.name)
        except Exception:
            pass

    if result.returncode == 2:
        print(f"  [stage-check] COPYRIGHT BLOCK — video deleted, skipping future attempts")
        return False

    return result.returncode == 0


def _push_localizations_inline(video_id: str, localizations: dict, channel: str):
    """Push pre-translated localizations to YouTube immediately after upload."""
    import json as _json
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        from googleapiclient.discovery import build

        cred_map = {
            "en": ROOT / "credentials" / "youtube_token.json",
            "ar": ROOT / "credentials" / "youtube_token_ar.json",
            "id": ROOT / "credentials" / "youtube_token_id.json",
            "sd": ROOT / "credentials" / "youtube_token_ar.json",
        }
        token_path = cred_map[channel]
        raw = token_path.read_text().strip() if token_path.exists() else ""
        if not raw:
            raise RuntimeError(
                f"YouTube token missing/empty: {token_path}\n"
                f"Run: python3 scripts/reauth_youtube.py --channel {channel}"
            )
        t = _json.loads(raw)
        scopes = ["https://www.googleapis.com/auth/youtube",
                  "https://www.googleapis.com/auth/youtube.force-ssl"]
        creds = Credentials(
            token=t.get("access_token"), refresh_token=t["refresh_token"],
            token_uri="https://oauth2.googleapis.com/token",
            client_id=t["client_id"], client_secret=t["client_secret"],
            scopes=scopes,
        )
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
            t["access_token"] = creds.token
            import os as _os
            tmp = token_path.with_suffix(".tmp")
            tmp.write_text(_json.dumps(t, indent=2))
            _os.replace(str(tmp), str(token_path))
        yt = build("youtube", "v3", credentials=creds)

        # Fetch existing localizations
        resp = yt.videos().list(part="localizations", id=video_id).execute()
        if not resp.get("items"):
            print(f"  ⚠ Could not fetch video {video_id} for localizations")
            return
        existing = resp["items"][0].get("localizations", {})

        # Push one language at a time (pushing all at once fails for CJK/Arabic)
        # YouTube needs ~60s to process a freshly uploaded video before accepting localizations
        import time as _time
        pushed = 0
        retry_langs = {}
        def _fit(t: str) -> str:          # YouTube title limit is 100 chars (4.12.2026: es/fr/pt titles ran over)
            from title_clean import strip_duration, strip_channel
            t = strip_duration(strip_channel(strip_duration((t or "").strip())))
            while len(t) > 100 and " • " in t:
                t = t[:t.rindex(" • ")].strip()
            return t if len(t) <= 100 else t[:100].rsplit(" ", 1)[0]
        for lang, data in localizations.items():
            data = dict(data, title=_fit(data.get("title", "")))
            existing[lang] = data
            try:
                yt.videos().update(
                    part="localizations",
                    body={"id": video_id, "localizations": existing}
                ).execute()
                pushed += 1
            except Exception as e:
                existing.pop(lang, None)        # a rejected language must not poison the next requests
                if "invalidVideoMetadata" in str(e) or "400" in str(e):
                    retry_langs[lang] = data
                else:
                    print(f"  ⚠ Could not push [{lang}]: {e}")
        if retry_langs:
            print(f"  ↺ {len(retry_langs)} langs got 400 — waiting 90s for YouTube to process video...")
            _time.sleep(90)
            for lang, data in retry_langs.items():
                existing[lang] = data
                try:
                    yt.videos().update(
                        part="localizations",
                        body={"id": video_id, "localizations": existing}
                    ).execute()
                    pushed += 1
                except Exception as e:
                    existing.pop(lang, None)
                    print(f"  ⚠ Could not push [{lang}] after retry: {e}")
        print(f"  → pushed {pushed}/{len(localizations)} localizations immediately")
    except Exception as e:
        print(f"  ⚠ Inline localization failed: {e} — skipping")


def _delete_youtube_video(video_id: str, channel: str = "id"):
    """Delete a YouTube video by ID using the channel credentials. Logs result."""
    import subprocess as _sp
    r = _sp.run(
        ["python3", str(ROOT / "scripts" / "delete_youtube_video.py"),
         "--channel", channel, video_id],
        capture_output=True, text=True,
    )
    if "Deleted:" in r.stdout:
        print(f"  ✓ Deleted replaced video {video_id} from YouTube")
    else:
        print(f"  ⚠ Could not delete {video_id}: {r.stdout.strip() or r.stderr.strip()[:100]}")


def _add_to_playlist(video_id: str, playlist_id: str, channel: str):
    """Add a video to a YouTube playlist using the channel credentials."""
    CREDS = {
        "en": ROOT / "credentials" / "youtube_token.json",
        "ar": ROOT / "credentials" / "youtube_token_ar.json",
        "id": ROOT / "credentials" / "youtube_token_id.json",
        "sd": ROOT / "credentials" / "youtube_token_ar.json",
    }
    cred_path = CREDS.get(channel)
    if not cred_path or not cred_path.exists():
        print(f"  ⚠ No credentials for channel={channel}, cannot add to playlist")
        return
    try:
        import google.oauth2.credentials
        import googleapiclient.discovery
        creds_data = yaml.safe_load(open(cred_path)) if cred_path.suffix == ".yaml" else __import__("json").loads(cred_path.read_text())
        creds = google.oauth2.credentials.Credentials(
            token=creds_data.get("token"),
            refresh_token=creds_data.get("refresh_token"),
            token_uri=creds_data.get("token_uri", "https://oauth2.googleapis.com/token"),
            client_id=creds_data.get("client_id"),
            client_secret=creds_data.get("client_secret"),
        )
        yt = googleapiclient.discovery.build("youtube", "v3", credentials=creds)
        yt.playlistItems().insert(
            part="snippet",
            body={"snippet": {"playlistId": playlist_id, "resourceId": {"kind": "youtube#video", "videoId": video_id}}},
        ).execute()
        print(f"  ✓ Added to playlist {playlist_id}")
    except Exception as e:
        print(f"  ⚠ Could not add to playlist {playlist_id}: {e}")


def _fix_ar_symlinks(old_path: Path, new_path: Path):
    """After an EN file moves to uploaded/, update any AR-queue symlinks that pointed to it."""
    for candidate in QUEUE_AR_DIR.glob("*.mp4"):
        try:
            if candidate.is_symlink() and Path(os.readlink(str(candidate))).resolve() == old_path.resolve():
                candidate.unlink()
                candidate.symlink_to(str(new_path))
        except Exception:
            pass


SHORT_PREFIXES = ("short_", "ar_short_", "sleep_short_", "funnel_", "visual_short_", "kw_short_")

TYPE_HISTORY_PATH = ROOT / "output" / "type_history_en.json"

# 4.12.2026 schedule-ahead (owner): long videos are uploaded up to 4 weeks early, private + publishAt = their slot
# (scripts/schedule_ahead.py calls this script with --slot). SLOT_DT makes the queue ordering behave as on that date.
SCHEDULE_PATH = ROOT / "data" / "schedule_ahead.json"
SLOT_DT = None


def _now() -> datetime:
    return SLOT_DT or datetime.now(timezone.utc)


def _load_schedule() -> dict:
    import json as _j
    try:
        return _j.loads(SCHEDULE_PATH.read_text()) if SCHEDULE_PATH.exists() else {}
    except Exception:
        return {}


def _slot_taken_now(queue: str) -> str | None:
    """A pre-uploaded video already owns the slot this cron run is for (within 4 h)."""
    now = datetime.now(timezone.utc)
    for iso in _load_schedule().get(queue, {}):
        t = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        if abs((t - now).total_seconds()) < 4 * 3600:
            return iso
    return None
TYPE_COOLDOWN_HRS = 23  # don't publish same video_type within this many hours


def _load_type_history() -> dict:
    """Load {video_type: last_published_iso} from disk."""
    try:
        if TYPE_HISTORY_PATH.exists():
            import json as _j
            return _j.loads(TYPE_HISTORY_PATH.read_text())
    except Exception:
        pass
    return {}


def _save_type_history(history: dict):
    import json as _j
    TYPE_HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    TYPE_HISTORY_PATH.write_text(_j.dumps(history, indent=2))


# 8.12.2026 owner: alternate THEMES between slots (not a week of peek-a-boo / colours in a row).
EN_THEMES = (("opposites", ("sensory_opposites", "sensory_bigsmall")),     # 31.12.2026 Opposites with Happy Bear
             ("colors", ("sensory_coloring", "sensory_sorting", "sensory_colors", "color_")),
             ("letters", ("abctrain", "alphabet", "abc_")),
             ("counting", ("counting", "sensory_train", "carousel", "sensory_cars_", "sensory_planes_", "number")),
             ("sleep", ("sensory_sleep", "lullab", "sleep")),
             ("peekaboo", ("peekaboo",)), ("aquarium", ("aquarium",)), ("vehicles", ("vehicles",)),
             ("stars", ("sensory_stars",)), ("highcontrast", ("highcontrast",)),
             ("dance", ("_bounce_", "_march_", "_calypso_", "_disco_", "dance")))


def en_theme(name: str) -> str:
    for theme, pats in EN_THEMES:
        if any(x in name for x in pats):
            return theme
    return "other"


def _neighbour_themes(queue: str) -> tuple[set, set]:
    """Themes of the slots right next to this one (previous, next) and two back, from schedule_ahead.json."""
    sched = _load_schedule().get(queue, {})
    now = _now()
    items = []
    for iso, v in sched.items():
        try:
            items.append((datetime.fromisoformat(iso.replace("Z", "+00:00")), en_theme(v.get("file", ""))))
        except Exception:
            pass
    before = [th for dt, th in sorted(items) if dt < now - timedelta(hours=1)][-2:]
    after = [th for dt, th in sorted(items) if dt > now + timedelta(hours=1)][:1]
    near = set(before[-1:]) | set(after)
    return near, set(before) - near


def _on_cooldown(video_type: str, history: dict) -> bool:
    """Return True if this type was published recently and should be deprioritised."""
    last_str = history.get(video_type)
    if not last_str:
        return False  # never published → free to go
    try:
        last = datetime.fromisoformat(last_str.replace("Z", "+00:00"))
        hours_ago = (_now() - last).total_seconds() / 3600
        return hours_ago < TYPE_COOLDOWN_HRS
    except Exception:
        return False
SHORT_MAX_SECS = 180  # YouTube Shorts hard limit


def _video_duration(path: Path) -> float | None:
    """Return video duration in seconds via ffprobe, or None on error."""
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
             "-of", "csv=p=0", str(path)],
            capture_output=True, text=True, timeout=5,
        )
        return float(r.stdout.strip()) if r.stdout.strip() else None
    except Exception:
        return None


def is_short(path: Path) -> bool:
    # 1. Check meta flag / prefix
    flagged = False
    meta_dur = None
    if path.name.startswith(SHORT_PREFIXES):
        flagged = True
    else:
        meta_path = path.parent / f"meta_{path.stem}.yaml"
        if meta_path.exists():
            try:
                m = yaml.safe_load(open(meta_path)) or {}
                flagged = bool(m.get("is_short", False))
                meta_dur = m.get("duration_sec")  # prefer meta over ffprobe (fast)
            except Exception:
                pass
    if not flagged:
        return False
    # 2. Verify actual duration ≤ SHORT_MAX_SECS (YouTube hard limit)
    # Use meta duration_sec if available (avoids slow ffprobe scan)
    dur = float(meta_dur) if meta_dur is not None else _video_duration(path)
    if dur is not None and dur > SHORT_MAX_SECS:
        return False  # too long for Shorts — treat as long video
    return True


def is_long(path: Path) -> bool:
    return not is_short(path)


def filter_queue(queue: list[Path], kind: str) -> list[Path]:
    if kind == "short":
        return [p for p in queue if is_short(p)]
    if kind == "long":
        return [p for p in queue if is_long(p)]
    # "any" — longs first (by mtime), then shorts (by mtime)
    longs  = [p for p in queue if is_long(p)]
    shorts = [p for p in queue if is_short(p)]
    return longs + shorts


def is_ready(mp4_path: Path) -> tuple[bool, str]:
    """Return (ready, reason). Video is ready only when meta+description+thumbnail exist."""
    meta_path  = mp4_path.parent / f"meta_{mp4_path.stem}.yaml"
    thumb_path = mp4_path.parent / f"thumb_{mp4_path.stem}.png"

    if not meta_path.exists():
        return False, "no meta file"
    if meta_path.stat().st_size == 0:
        return False, "meta file is 0 bytes"

    meta = yaml.safe_load(open(meta_path)) or {}
    if meta.get("upload_blocked"):
        return False, f"upload_blocked: {meta.get('upload_blocked')}"
    if not meta.get("title", "").strip():
        return False, "empty title"
    if not meta.get("description", "").strip():
        return False, "empty description"
    if not thumb_path.exists():
        return False, "no thumbnail"
    if thumb_path.stat().st_size == 0:
        return False, "thumbnail is 0 bytes"

    return True, "ok"


def main():
    parser = argparse.ArgumentParser(description="Publish queue to YouTube")
    parser.add_argument("--dry-run",     action="store_true")
    parser.add_argument("--limit",       type=int, default=1, help="Max videos to upload (default 1)")
    parser.add_argument("--type",          choices=["short", "long", "any"], default="any",
                        help="Filter: short=60s videos, long=30min videos, any=no filter")
    parser.add_argument("--fallback-type", choices=["short", "long", "any"], default=None,
                        help="If --type queue is empty, publish this type instead")
    parser.add_argument("--no-schedule", action="store_true", default=False,
                        help="Upload as public immediately (default: use upload_day/time from meta)")
    parser.add_argument("--queue", choices=["en", "ar", "id", "sd"], default="en",
                        help="Queue: en=Happy Bear Kids, ar=AR Kids, id=Classical Night Relax, sd=Sacred Drift")
    parser.add_argument("--slot", help="schedule-ahead: upload private with publishAt=SLOT (ISO, UTC) and order the queue as on that date")
    parser.add_argument("--file", help="Publish a specific MP4 file from the queue (by filename, bypasses ordering)")
    args = parser.parse_args()

    global SLOT_DT
    if args.slot:
        SLOT_DT = datetime.fromisoformat(args.slot.replace("Z", "+00:00"))
        args.limit, args.fallback_type = 1, None
        if args.slot in _load_schedule().get(args.queue, {}):
            print(f"slot {args.slot} already scheduled"); return
    elif args.queue in ("en", "sd") and args.type == "long" and not args.dry_run:
        taken = _slot_taken_now(args.queue)
        if taken:
            print(f"slot {taken} already has a pre-uploaded video (schedule_ahead) — nothing to publish now"); return

    active_queue_dir = QUEUE_DIRS[args.queue]
    active_queue_dir.mkdir(parents=True, exist_ok=True)
    UPLOADED_DIR.mkdir(parents=True, exist_ok=True)

    if args.file:
        specific = active_queue_dir / args.file
        if not specific.exists():
            print(f"File not found: {specific}")
            return
        all_mp4s  = [specific]
        all_queue = [specific]
    else:
        type_history = _load_type_history() if args.queue == "en" else {}
        near_th, far_th = _neighbour_themes(args.queue) if args.queue == "en" else (set(), set())

        _draws: dict = {}

        def _theme_draw(th: str, rank: int) -> float:
            """Random position of a theme for this slot (seeded by the slot date: dry-run == real run);
            a theme's best video rank nudges it forward (0.25 per rank step) so analytics still count."""
            if th not in _draws:
                import random as _rnd
                _draws[th] = _rnd.Random(f"{_now().date()}-{th}").random()
            return _draws[th] + 0.25 * rank

        def _sort_key(p: Path):
            name = p.name
            # EN kids: rotate video types — no same type two days in a row
            if active_queue_dir == QUEUE_DIR:
                # 25.11.2026 analytics (28 d): counting best, then 6-8 min lullabies, high contrast, March/Parade/Bounce
                # 7.12: game pilots coloring/sorting rank 0 (owner: queue both, judge by analytics)
                # dances; "Disco" titles 4-5x weaker; 4.12: Bounce Party 89-132 views/day (= counting) -> rank 2; classical "for Kids" 6-16 views -> last (not generated any more)
                if name.startswith(("kids_classical_", "sort_fix_", "sleep_program_")):
                    return (5, 9, p.stat().st_mtime)
                rank = 6
                # 25.12.2026 analytics (Dec): lullabies 743 views/7 d, 1164/14 d; Number Train 513/4 d, 1080/18 d; colours 1211/16 d;
                # 12-min Bounce 1221/30 d; short "Count 1 to 10 with X & Y" only 4-377 -> lullabies up to 0, Bounce 1, short counting down to 2
                for pat, r in (("sensory_opposites", 0), ("sensory_bigsmall", 0), ("sensory_coloring", 0), ("sensory_sorting", 0), ("sensory_train", 0), ("sensory_carousel", 0), ("sensory_cars_", 0), ("sensory_planes_", 0), ("sensory_abctrain", 0), ("sensory_colors", 0), ("sensory_sleep", 0), ("lullab", 0),
                               ("_bounce_", 1), ("sensory_vehicles", 1), ("sensory_stars", 1), ("counting", 2), ("highcontrast", 2), ("peekaboo", 2),
                               ("aquarium", 3), ("_march_", 4),
                               ("_calypso_", 5), ("_disco_", 8)):
                    if pat in name:
                        rank = r
                        break
                # Read video_type from meta for rotation check
                meta_p = p.parent / f"meta_{p.stem}.yaml"
                vtype = "unknown"
                try:
                    if meta_p.exists():
                        vtype = (yaml.safe_load(meta_p.read_text()) or {}).get("video_type", "unknown")
                except Exception:
                    pass
                # on cooldown → priority 3 (goes to end); free → priority 1
                th = en_theme(name)
                pri = 3 if _on_cooldown(vtype, type_history) or th in near_th else (2 if th in far_th else 1)
                if rank >= 5:
                    return (pri, rank, 0, p.stat().st_mtime)
                # 9.12 owner: themes in random order (not a fixed cycle); random per slot date, better themes a bit likelier
                return (pri, _theme_draw(th, rank), rank, p.stat().st_mtime)
            if active_queue_dir == QUEUE_SD_DIR:
                if name.startswith("sd_comp_"):
                    # Made for today's programme slot (meta publish_dow) → first; then today's theme; then others
                    dow_now     = _now().weekday()
                    today_theme = SD_DOW_THEME[dow_now]
                    today_cats  = SD_DOW_COMP_CATS.get(today_theme, [])
                    is_today    = any(f"sd_comp_{cat}_" in name for cat in today_cats)
                    priority = 0 if is_today else 1
                    meta_p = p.parent / f"meta_{p.stem}.yaml"
                    try:
                        slot = (yaml.safe_load(meta_p.read_text()) or {}).get("publish_dow") if meta_p.exists() else None
                    except Exception:
                        slot = None
                    if slot is not None:
                        priority = -1 if slot == dow_now else 1   # another day's slot: wait for its day
                    # 24.11.2026: 1-hour videos get ~3x the views of 3-10 h ones -> long programmes go after them
                    try:
                        t = (yaml.safe_load(meta_p.read_text()) or {}).get("title", "") if meta_p.exists() else ""
                    except Exception:
                        t = ""
                    if priority >= 0 and re.search(r"\b([3-9]|10) Hours?\b", t):
                        priority = 2
                elif name.startswith("sd_piano_"):
                    # 24.11.2026 classical: on its publish_dow days only (Wed + Sat)
                    meta_p = p.parent / f"meta_{p.stem}.yaml"
                    try:
                        slot = (yaml.safe_load(meta_p.read_text()) or {}).get("publish_dow") if meta_p.exists() else None
                    except Exception:
                        slot = None
                    dnow = _now().weekday()
                    priority = -2 if (dnow in slot if isinstance(slot, list) else slot == dnow) else 9
                elif "_code_" in name and name.startswith("sd_short_"):
                    # Procedural short (make_sd_video --with-short) — always first in the shorts slot
                    priority = -1
                elif name.startswith("sd_sound_design_") or name.startswith("ambient_") or name.startswith("fire_"):
                    priority = 2
                elif name.startswith("sd_classical_"):
                    priority = 3
                else:
                    priority = 2
                return (priority, 0, p.stat().st_mtime)
            return (0, 0, p.stat().st_mtime)

        all_mp4s = sorted(
            [p for p in active_queue_dir.glob("*.mp4")
             if "test_" not in p.name and p.exists()],   # p.exists() skips broken symlinks
            key=_sort_key
        )
        all_queue = filter_queue(all_mp4s, args.type)
        # 27.12.2026 owner: SD Wed + Sat = piano only. Without a ready sd_piano_* the slot stays EMPTY
        # (before, _sort_key fell through to sd_comp_* meditations). Mon = one meditation, never piano-less fill elsewhere.
        if active_queue_dir == QUEUE_SD_DIR and args.type == "long":
            if _now().weekday() in SD_PIANO_DOWS:
                all_queue = [p for p in all_queue if p.name.startswith("sd_piano_")]
                if not all_queue:
                    print(f"SD {_now():%a %Y-%m-%d}: piano slot, no sd_piano_* in queue — slot left empty")
                    return
            else:
                all_queue = [p for p in all_queue if not p.name.startswith("sd_piano_")]
            # 27.12.2026: a 3-minute single track is not a long video for the 20:00 slot
            def _mins(p):
                try:
                    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                                capture_output=True, text=True, timeout=30).stdout or 0) / 60
                except Exception:
                    return 0
            all_queue = [p for p in all_queue if _mins(p) >= SD_LONG_MIN_MINUTES]
            # themes held back for a while (owner 27.12.2026: Crown Chakra went out 28.12 -> none in January)
            for pat, until in SD_HOLD_THEMES.items():
                if _now().strftime("%Y-%m-%d") < until:
                    all_queue = [p for p in all_queue if pat not in p.name]

    # Split into ready (have meta+description+thumbnail) and not-ready
    ready_queue   = []
    not_ready     = []
    for p in all_queue:
        ok, reason = is_ready(p)
        if ok:
            ready_queue.append(p)
        else:
            not_ready.append((p, reason))

    shorts_count = len([p for p in all_mp4s if is_short(p)])
    longs_count  = len([p for p in all_mp4s if is_long(p)])
    print(f"\nPublish queue ({args.queue.upper()}) — {len(all_mp4s)} total ({longs_count} long, {shorts_count} short)")
    print(f"  Ready to publish: {len(ready_queue)}")
    if not_ready:
        print(f"  Waiting (missing meta/thumb): {len(not_ready)}")
        for p, reason in not_ready[:5]:
            print(f"    - {p.name}: {reason}")
        if len(not_ready) > 5:
            print(f"    ... and {len(not_ready)-5} more")

    if not ready_queue:
        if args.fallback_type:
            print(f"\nNo {args.type} videos ready — falling back to {args.fallback_type}")
            args.type = args.fallback_type
            all_queue   = filter_queue(all_mp4s, args.type)
            ready_queue = []
            not_ready   = []
            for p in all_queue:
                ok, reason = is_ready(p)
                if ok:
                    ready_queue.append(p)
                else:
                    not_ready.append((p, reason))
            if not ready_queue:
                print(f"No {args.type} videos ready either. Queue empty.")
                return
        else:
            print(f"\nNo videos ready to publish (type={args.type}). Check meta+thumbnail.")
            return

    plan  = load_plan()
    limit = args.limit if args.limit > 0 else len(ready_queue)

    print(f"\nUploading up to {limit} video(s) (type={args.type})")
    if args.dry_run:
        print("DRY RUN mode")

    uploaded = 0
    failed   = 0

    # Duplicate check module (soft import — works even if registry not built yet)
    try:
        from duplicate_check import check_duplicate
        _dup_check_available = True
    except ImportError:
        _dup_check_available = False

    for mp4_path in ready_queue:   # 27.12.2026: a skipped duplicate no longer uses up the slot - take the next file
        if uploaded >= limit:
            break
        metadata = load_sidecar(mp4_path) or match_metadata(mp4_path.name, plan)

        # --- Duplicate guard ---
        if _dup_check_available and args.queue in ("en", "sd"):
            is_dup, dup_reason = check_duplicate(
                mp4_path, metadata, args.queue, dry_run=args.dry_run
            )
            if is_dup:
                print(f"  ⚠ SKIPPED (duplicate): {mp4_path.name}")
                failed += 1
                continue

        if args.slot:
            metadata = dict(metadata or {}, _publish_at=args.slot)
        success  = upload_video(
            mp4_path, metadata,
            schedule=not args.no_schedule,
            dry_run=args.dry_run,
            channel=args.queue,
        )

        if success:
            if not args.dry_run and args.queue == "en":
                # Record this type as recently published for rotation
                try:
                    vtype = (metadata or {}).get("video_type", "")
                    if vtype:
                        h = _load_type_history()
                        h[vtype] = _now().strftime("%Y-%m-%dT%H:%M:%SZ")
                        _save_type_history(h)
                except Exception:
                    pass
            if not args.dry_run:
                # Check for AR symlinks before touching the MP4
                ar_symlinks = [
                    c for c in QUEUE_AR_DIR.glob("*.mp4")
                    if c.is_symlink() and Path(os.readlink(str(c))).resolve() == mp4_path.resolve()
                ]
                if ar_symlinks:
                    # AR still needs the file — move to uploaded/ and update symlinks
                    dest = UPLOADED_DIR / mp4_path.name
                    shutil.move(str(mp4_path), str(dest))
                    _fix_ar_symlinks(mp4_path, dest)
                    print(f"  → moved to uploaded/ (AR symlink exists)")
                else:
                    # No AR dependency — delete MP4 immediately to free disk space
                    mp4_size_mb = mp4_path.stat().st_size // (1024 * 1024)
                    mp4_path.unlink()
                    print(f"  → MP4 deleted ({mp4_size_mb}MB freed)")
                for suffix in [f"thumb_{mp4_path.stem}.png", f"meta_{mp4_path.stem}.yaml"]:
                    side = mp4_path.parent / suffix
                    if side.exists():
                        shutil.move(str(side), str(UPLOADED_DIR / suffix))
                # Push pre-translated localizations immediately, or fall back to background script
                meta_dest = UPLOADED_DIR / f"meta_{mp4_path.stem}.yaml"
                if meta_dest.exists():
                    try:
                        uploaded_meta = yaml.safe_load(open(meta_dest)) or {}
                        yt_id         = uploaded_meta.get("youtube_id", "")
                        pre_locs      = uploaded_meta.get("localizations", {})
                    except Exception:
                        yt_id    = ""
                        pre_locs = {}
                    if yt_id and pre_locs:
                        # Push pre-translated localizations immediately (one lang at a time)
                        _push_localizations_inline(yt_id, pre_locs, args.queue)
                    elif yt_id:
                        # No pre-translations — fall back to background localization
                        subprocess.Popen(
                            [sys.executable, "-u",
                             str(ROOT / "scripts" / "localize_all_videos.py"),
                             "--channel", args.queue, "--video-id", yt_id],
                            stdout=open(ROOT / "logs" / "localize_auto.log", "a"),
                            stderr=subprocess.STDOUT,
                        )
                        print(f"  → localization started in background ({yt_id})")
                    # Add to playlist if specified in meta
                    if yt_id:
                        playlist_id = uploaded_meta.get("playlist_id", "")
                        if playlist_id:
                            _add_to_playlist(yt_id, playlist_id, args.queue)
                # Auto-delete replaced video if meta has replace_id
                meta_dest = UPLOADED_DIR / f"meta_{mp4_path.stem}.yaml"
                if meta_dest.exists():
                    try:
                        m = yaml.safe_load(open(meta_dest)) or {}
                        old_id = m.get("replace_id")
                        if old_id:
                            _delete_youtube_video(old_id, channel=args.queue)
                    except Exception as e:
                        print(f"  ⚠ replace_id cleanup failed: {e}")
            if not args.dry_run and _dup_check_available and args.queue in ("en", "sd"):
                try:
                    from duplicate_check import register_upload
                    _um = yaml.safe_load(open(UPLOADED_DIR / f"meta_{mp4_path.stem}.yaml")) or {}
                    if _um.get("youtube_id"):
                        register_upload(args.queue, _um["youtube_id"], (metadata or {}).get("title", ""))
                except Exception as e:
                    print(f"  ⚠ registry: {e}")
            if args.slot and not args.dry_run:
                import json as _j
                try:
                    um = yaml.safe_load(open(UPLOADED_DIR / f"meta_{mp4_path.stem}.yaml")) or {}
                except Exception:
                    um = {}
                sch = _load_schedule()
                sch.setdefault(args.queue, {})[args.slot] = {
                    "file": mp4_path.name, "title": (metadata or {}).get("title", ""), "youtube_id": um.get("youtube_id", ""),
                    "uploaded": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
                SCHEDULE_PATH.parent.mkdir(parents=True, exist_ok=True)
                SCHEDULE_PATH.write_text(_j.dumps(sch, indent=1, ensure_ascii=False))
                print(f"  → scheduled for {args.slot} ({um.get('youtube_id', '?')})")
            uploaded += 1
        else:
            failed += 1
            break      # real upload failure: stop (do not burn quota on the rest of the queue)

    print(f"\n{'='*50}")
    print(f"  Uploaded: {uploaded}   Failed: {failed}")
    print(f"{'='*50}\n")


if __name__ == "__main__":
    main()
