"""Build episodes/carrington-event-1859/episode.yaml from script_draft.py (29.12.2026)."""
import sys
from pathlib import Path
import yaml
EP = Path("/opt/kids_channel/history_channel/episodes/carrington-event-1859")
sys.path.insert(0, str(EP))
from script_draft import SCENES  # noqa: E402

def c(n, detail=None, **kw):
    d = {"file": f"curid:{n}"}
    if detail: d["detail"] = detail
    d.update(kw); return d
D = [0.5, 0.45, 1.6]
CARR = 159456805


def trove(art, title, date, crop, key, detail=None):
    d = {"file": f"web:trove:{art}#{key}", "image": "https://trove.nla.gov.au/", "page_url": f"https://trove.nla.gov.au/newspaper/article/{art.replace('art', '')}",
         "rights": "Public domain (published 1859)", "credit": "Trove, National Library of Australia", "title": title, "date": date, "crop": crop}
    if detail: d["detail"] = detail
    return d


BP = "The Border Post (Albury), 7 September 1859: 'The Aurora and the Telegraph'"
IMAGES = {
 "cold-open": [c(20603856), c(18311640), c(202979364), c(43349606), c(CARR)],
 "redhill": [c(93291931), c(93291931, D), c(93363317), c(93363317, D), c(18314778), c(18311826), c(93501695)],
 "flare": [c(CARR), c(CARR, [0.55, 0.5, 2.0], match="two points"), c(CARR, [0.45, 0.4, 2.6]), c(CARR, [0.5, 0.5, 1.3]), c(18311669, [0.4, 0.5, 2.0]), c(18311669)],
 "kew": [c(88936338), c(88936338, D), c(11021849, match="Balfour Stewart"), c(109867498)],
 "sky": [c(18311640), c(18311640, D), c(93363319), c(2597309), c(2597311), c(40921234), c(26543110)],
 "cities": [c(7485628), c(7485628, D), c(5400123), c(1113712), c(1176982)],
 "miners": [c(202979364), c(202979364, D), c(202975518), c(12459168), c(202974055), c(36573708, match="Far away")],
 "telegraph": [c(43349606), c(43349606, D), c(53469757), c(53469757, D), c(43349606, [0.3, 0.5, 2.0])],
 "battery": [c(30867250), c(30867250, D), c(30867250, [0.4, 0.5, 2.0])],
 "south": [c(51642290), trove("art285492840", BP, "1859-09-07", [0.79, 0.665, 1.0, 0.80], "head", detail=[0.5, 0.3, 1.5]),
           trove("art285492840", BP, "1859-09-07", [0.79, 0.665, 1.0, 0.80], "head2"),
           trove("art285492840", BP + " (continued)", "1859-09-07", [0.79, 0.79, 1.0, 0.95], "fire"),
           trove("art3722206", "The Moreton Bay Courier (Brisbane), 7 September 1859: 'Southern Aurora'", "1859-09-07", [0.68, 0.262, 0.815, 0.36], "head"),
           trove("art5687924", "The Argus (Melbourne), 12 September 1859: the Observatory's log of the Aurora Australis, 2 September", "1859-09-12", [0.52, 0.18, 0.64, 0.30], "log"),
           c(39720524), c(39695598)],
 "loomis": [c(16293539), c(67711863), c(12206236, match="Smithsonian"), c(43877974), c(66211270)],
 "meaning": [c(18311897), c(18311897, D), c(93336031), c(93363810), c(151644710, match="Today we call")],
 "devils-jump": [c(64087396), c(88881525), c(48182904), c(1113375), c(64087396, D)],
 "today": [c(149674311), c(145757028), c(187619263, match="In July 2012"), c(92401783), c(149674311, D)],
 "closing": [c(65495008), c(65495008, D), c(193154060), c(64702817)],
}
meta = {
 "title": "The Carrington Event, 1859: The Day the Sun Set the Telegraph on Fire",
 "intro_chapter": "1-2 September 1859",
 "subtitle": "The greatest solar storm in recorded history",
 "slug": "carrington-event-1859", "language": "en", "era": [1849, 1910],
 "visual_context": "1859 aurora borealis solar storm telegraph",
 "voice": {"backend": "kokoro", "name": "bm_george", "lang": "en-gb", "speed": 0.9},
 "music": {"generate": True, "seed": 1859, "mood": "mysterious"},
 "tags": ["Carrington Event", "solar storm", "1859", "Richard Carrington", "solar flare", "geomagnetic storm",
          "northern lights", "aurora borealis", "telegraph", "Elias Loomis", "space weather", "history of science", "Archive Tales"],
 "references": [
  "R. C. Carrington, 'Description of a Singular Appearance seen in the Sun on September 1, 1859', Monthly Notices RAS 20 (1859)",
  "E. Loomis, 'The great auroral exhibition of Aug. 28th to Sept. 4th, 1859', American Journal of Science (1859-1861)",
  "Wikipedia: Carrington Event; Richard Christopher Carrington; Elias Loomis; March 1989 geomagnetic storm; May 2024 solar storms",
 ],
 "summary": ("On 1 September 1859 the astronomer Richard Carrington saw the first solar flare ever recorded. Within a day "
             "the greatest geomagnetic storm in history lit the sky from Canada to Colombia, woke gold miners in the Rockies "
             "and set telegraph offices sparking, while two operators in Boston and Portland talked for two hours on current "
             "sent by the Sun. The story of the storm, the scientists who studied it, and what it would mean today."),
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
