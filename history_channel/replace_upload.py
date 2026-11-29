#!/usr/bin/env python3
"""After an episode was re-rendered (e.g. new channel voice 29.11.2026): take the OLD private upload off the schedule
(stays private, NOT deleted - the owner decides) and let auto_upload.py upload the new render into the same slot.

    .venv/bin/python replace_upload.py episodes/<ep>
"""
import datetime as dt
import sys
from pathlib import Path

import yaml

from pipeline import publish, research

ROOT = Path(__file__).resolve().parent


def main(ep_dir: Path):
    research.load_env()
    b = ep_dir / "build"
    idf, atf = b / "youtube_id.txt", b / "publish_at.txt"
    if not idf.exists():
        print("no previous upload - nothing to replace")
        return
    vid = idf.read_text().strip()
    at = atf.read_text().strip() if atf.exists() else ""
    ep = {**yaml.safe_load(open(ROOT / "channel.yaml")), **yaml.safe_load(open(ep_dir / "episode.yaml"))}
    yt = publish.youtube_client(ep, str(ROOT / "client_secret.json"))
    cur = yt.videos().list(part="status", id=vid).execute()["items"]
    if cur and cur[0]["status"]["privacyStatus"] == "public":
        print(f"{vid} is already PUBLIC - not replacing")
        return
    if cur:
        yt.videos().update(part="status", body={"id": vid, "status": {"privacyStatus": "private",
                           "selfDeclaredMadeForKids": False}}).execute()     # no publishAt -> stays private, unscheduled
    idf.rename(b / f"youtube_id_replaced_{vid}.txt")
    if at:
        atf.rename(b / f"publish_at_replaced_{vid}.txt")
        when = dt.datetime.fromisoformat(at.replace("Z", "+00:00"))
        if when > dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=1):
            (b / "want_slot.txt").write_text(at + "\n")        # auto_upload puts the new version into the same slot
    with open(ROOT / "REPLACED_UPLOADS.md", "a") as f:
        f.write(f"- {dt.date.today()} {ep_dir.name}: old private upload https://youtu.be/{vid} unscheduled (slot {at}); "
                f"new render goes to the same slot. Delete the old one in Studio when convenient.\n")
    print(f"{vid} unscheduled; new render will take slot {at or 'next free'}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
