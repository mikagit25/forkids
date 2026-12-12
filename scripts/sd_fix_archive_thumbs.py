"""Re-make thumbnails of renamed Sacred Drift stream archives without emoji boxes (owner 12.12.2026).
Uses live_stream._make_sd_thumbnail (now emoji-safe, clean theme frames). State: data/sd_archive_thumbs_fixed.json"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import live_stream as L
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

MOOD = [("sleep", "sleep"), ("rain", "sleep"), ("cosmic", "sleep"), ("night", "sleep"), ("nature", "nature"),
        ("earth", "nature"), ("focus", "nature"), ("jazz", "sleep"), ("classical", "sleep"), ("healing", "healing"), ("sound", "healing")]
dry = "--dry-run" in sys.argv
MAX = int(sys.argv[sys.argv.index("--max") + 1]) if "--max" in sys.argv else 999
n = 0
ren = json.loads((ROOT / "data/sd_archives_renamed.json").read_text())
st_p = ROOT / "data/sd_archive_thumbs_fixed.json"
done = json.loads(st_p.read_text()) if st_p.exists() else {}
yt = None if dry else build("youtube", "v3", credentials=Credentials.from_authorized_user_file(str(ROOT / "credentials/youtube_token_ar.json")), cache_discovery=False)
for vid, r in ren.items():
    if vid in done: continue
    if n >= MAX: break
    n += 1
    t = r["new"]; low = t.lower()
    mood = next((m for k, m in MOOD if k in low), "healing")
    m = re.search(r"• (\d+) Hour", t)
    badge = f"{m.group(1)}H" if m else "VOD"
    base = L._sd_find_thumbnail(Path("x_1.mp4"), ROOT / "sacred_drift/output/queue", mood)
    out = L._make_sd_thumbnail(base, t, mood, badge)
    print(vid, mood, badge, out.name)
    if dry: continue
    yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(out), mimetype="image/png")).execute()
    done[vid] = out.name; st_p.write_text(json.dumps(done, indent=1))
print("done", len(done), "left", len([v for v in ren if v not in done]))
