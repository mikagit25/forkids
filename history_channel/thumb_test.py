#!/usr/bin/env python3
"""Alternative thumbnails for YouTube Studio «Test & compare» (28.12.2026).

    python thumb_test.py episodes/cholera-1854 B '{"style": "hook", "image": "...", "hook": "...", "arrow": [0.6, 0.4]}'

Writes thumb_tests/<episode>/<name>.jpg (A = the current build/thumbnail.jpg is copied alongside).
The episode's own thumbnail is not changed; when a test wins, copy its settings into episode.yaml `thumbnail:`.
"""
import json
import shutil
import sys
from pathlib import Path

import yaml

from pipeline import thumbs

ROOT = Path(__file__).resolve().parent


def main():
    ep_dir, name, cfg = Path(sys.argv[1]), sys.argv[2], json.loads(sys.argv[3])
    episode = yaml.safe_load((ep_dir / "episode.yaml").read_text())
    episode["thumbnail"] = {**(episode.get("thumbnail") or {}), **cfg}
    man = json.loads((ep_dir / "manifest.json").read_text())
    out = ROOT / "thumb_tests" / ep_dir.name
    out.mkdir(parents=True, exist_ok=True)
    if (ep_dir / "build" / "thumbnail.jpg").exists() and not (out / "A.jpg").exists():
        shutil.copy(ep_dir / "build" / "thumbnail.jpg", out / "A.jpg")
    thumbs.render(ep_dir, episode, man, out / f"{name}.jpg")
    with (out / "settings.yaml").open("a") as f:
        yaml.safe_dump({name: cfg}, f, allow_unicode=True)


if __name__ == "__main__":
    main()
