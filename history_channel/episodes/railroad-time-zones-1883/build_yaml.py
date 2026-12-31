"""Build episodes/railroad-time-zones-1883/episode.yaml from script_draft.py (29.12.2026)."""
import sys
from pathlib import Path
import yaml
EP = Path("/opt/kids_channel/history_channel/episodes/railroad-time-zones-1883")
sys.path.insert(0, str(EP))
from script_draft import SCENES  # noqa: E402


def c(n, detail=None, **kw):
    d = {"file": f"curid:{n}"}
    if detail: d["detail"] = detail
    d.update(kw); return d


D = [0.5, 0.45, 1.6]
ALB = [0.22, 0.2, 0.8, 0.78]        # Royal Observatory album ca 1900: photo inside the green mount
ALBP = [0.28, 0.15, 0.74, 0.72]     # same, portrait pages
IMAGES = {
 "cold-open": [c(31118675), c(23987812), c(14674787), c(1358625), c(17057506)],
 "sun-time": [c(194392418), c(194392418, [0.5, 0.5, 2.0]), c(14674787, [0.5, 0.5, 1.7]), c(14693187), c(62625521), c(99571582), c(45984947)],
 "railroads": [c(88196236), c(88196236, [0.35, 0.4, 1.8]), c(88196240), c(171086844), c(138210606), c(22883120), c(37787719),
               c(90056097), c(90056255), c(329015)],
 "tables": [c(23987812, [0.5, 0.3, 2.0]), c(23987812, [0.5, 0.65, 2.2]), c(54477349), c(18056806),
            c(18236966, match="Allegheny Observatory"), c(11434828, match="Samuel Langley"), c(151843079)],
 "dowd": [c(99109147), c(12006636), c(49821497), c(75088125), c(223821), c(223821, [0.5, 0.5, 2.0]), c(1770940), c(32854169),
          c(32854169, [0.5, 0.5, 1.8]), c(22622179), c(12006582)],
 "fleming": [c(18450852), c(199445159), c(92207321, match="Intercolonial"), c(148026290, match="built railways"), c(66616098),
             c(66616098, [0.45, 0.45, 2.0]), c(11488098, match="Cleveland Abbe"), c(6517702), c(18461441)],
 "allen": [c(85125230, match="William Frederick Allen"), c(85125230, [0.5, 0.5, 1.8]), c(44281862), c(90056447), c(202825, [0.5, 0.5, 1.6]),
           c(223824), c(64877871), c(90056499), c(15266272)],
 "chicago": [c(17057506, match="Chicago"), c(69780201), c(69780201, [0.5, 0.5, 1.8]), c(1358625, [0.35, 0.5, 2.0], match="Intercolonial"),
             c(1358625, [0.65, 0.5, 2.0]), c(61144935), c(61142226), c(12006546)],
 "sentinel": [c(7305263), c(7305263, [0.5, 0.5, 1.6]), c(61144940), c(34057005), c(105163631), c(105163631, D)],
 "noon": [c(31118675, match="Sunday"), c(31118675, [0.5, 0.75, 2.2]), c(31118675, [0.5, 0.3, 1.8]), c(67987732), c(43349606), c(12006628),
          c(67635781)],
 "greenwich": [c(262140), c(85126534), c(262144), c(35828325, crop=ALB), c(35828327, crop=ALB), c(35828348, crop=ALB),
               c(32463991), c(62413538), c(35828352, crop=ALB)],
 "law": [c(67258482), c(67258559), c(67258559, [0.6, 0.45, 2.0]), c(192028430), c(192028430, D)],
 "today": [c(121672852), c(121672852, [0.5, 0.5, 1.8]), c(112397099), c(109924925), c(146425893), c(6878131)],
 "closing": [c(84283), c(10088775), c(10088775, [0.3, 0.6, 1.8]), c(10244500), c(10244500, [0.5, 0.35, 1.8])],
}

# 31.12.2026: Commons pool review (pool-time) — Fleming 1915 biography plates, PSM 1884 standard-time map, 1893 German
# switch-over notice, 1918 Standard Time / daylight saving cartoon, 1926 world-clock atlas page, 1906 telegraph office
IMAGES["fleming"] += [c(44289345), c(41889733, match="Born in Scotland"), c(44289317, match="built railways across Canada"),
                      c(41889650)]
IMAGES["noon"] += [c(16632014, match="telegraph operators waited at their instruments"),
                   c(11409618, match="started again on standard time")]
IMAGES["greenwich"] += [c(15212340, match="the world was moving in the same direction")]
IMAGES["law"] += [c(1943027, match="introduced daylight saving time")]
IMAGES["today"] += [c(132560573, match="every major country in the world")]
meta = {
 "title": "Railroad Time, 1883: The Day of Two Noons",
 "intro_chapter": "18 November 1883",
 "subtitle": "How the railroads gave America its time zones",
 "slug": "railroad-time-zones-1883", "language": "en", "era": [1850, 1920],
 "visual_context": "1880s American railroad station clock telegraph timetable",
 "voice": {"backend": "kokoro", "name": "bm_george", "lang": "en-gb", "speed": 0.9},
 "music": {"generate": True, "seed": 1883, "mood": "curious"},
 "thumbnail": {"scene": "cold-open", "style": "color", "image": "commons:31118675", "center": [0.5, 0.4], "text": "left",
               "big": "RAILROAD TIME", "small": "AMERICA · 1883", "hook": "THE DAY OF\nTWO NOONS", "small_hook": "Standard time, 18 November 1883"},
 "tags": ["railroad time", "standard time", "time zones", "1883", "day of two noons", "Sandford Fleming", "Charles Dowd",
          "William F. Allen", "General Time Convention", "International Meridian Conference", "Greenwich", "Standard Time Act 1918",
          "history of time", "railroad history", "history documentary", "Archive Tales"],
 "references": [
  "W. F. Allen, 'History of the Adoption of Standard Time', Proceedings of the American Metrological Society (1884)",
  "International Conference held at Washington for the purpose of fixing a Prime Meridian and a Universal Day, October 1884: Protocols of the Proceedings (Washington, 1884)",
  "C. F. Dowd, A System of National Time for Railroads (1870)",
  "Wikipedia: Standard time; History of time in the United States; Charles F. Dowd; Sandford Fleming; International Meridian Conference; Standard Time Act",
 ],
 "summary": ("Until 1883 every American town kept its own time by its own sun, and the railroads ran on some fifty times of their own. "
             "On Sunday 18 November 1883, without any law, the railroads of the United States and Canada set their clocks to four "
             "standard zones, and in many towns the clocks struck noon twice. The story of the schoolteacher, the engineer and the "
             "timetable editor behind standard time, the protests that the sun had lost its job, the 1884 meridian conference, and the law that came 35 years later."),
}
scenes = []
for sid, ch, date, txt in SCENES:
    s = {"id": sid}
    if ch: s["chapter"] = ch
    if date: s["date"] = date
    s["narration"] = txt.strip(); s["images"] = IMAGES.get(sid, [])
    if sid == "cold-open": s["montage"] = True
    scenes.append(s)
meta["scenes"] = scenes
(EP / "episode.yaml").write_text(yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=200))
print(sum(len(s["images"]) for s in scenes), "image entries")
