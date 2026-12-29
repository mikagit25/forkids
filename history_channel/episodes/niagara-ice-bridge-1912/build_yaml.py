"""Build episodes/niagara-ice-bridge-1912/episode.yaml from script_draft.py (29.12.2026)."""
import sys
from pathlib import Path
import yaml
EP = Path("/opt/kids_channel/history_channel/episodes/niagara-ice-bridge-1912")
sys.path.insert(0, str(EP))
from script_draft import SCENES  # noqa: E402


def c(n, detail=None, **kw):
    d = {"file": f"curid:{n}"}
    if detail: d["detail"] = detail
    d.update(kw); return d


def trove(art, title, date, crop, key, detail=None, **kw):
    d = {"file": f"web:trove:{art}#{key}", "image": "https://trove.nla.gov.au/", "page_url": f"https://trove.nla.gov.au/newspaper/article/{art.replace('art', '')}",
         "rights": "Public domain (published 1912)", "credit": "Trove, National Library of Australia", "title": title, "date": date, "crop": crop}
    if detail: d["detail"] = detail
    d.update(kw); return d


D = [0.5, 0.45, 1.6]
ST = [0.04, 0.08, 0.5, 0.92]          # left half of a stereo card
ARG = "The Argus (Melbourne), 19 March 1912: 'Niagara Disaster. Ice-bridge breaks. Thrilling scenes' (from our correspondent, Toronto, 14 Feb.)"
ADL = "Express and Telegraph (Adelaide), 16 March 1912: 'Down the Niagara Rapids. Ice Bridge Collapses'"
SYD = "Evening News (Sydney), 6 February 1912: 'Hurled Over the Falls. Niagara Ice Bridge Breaks. Three Lives Lost'"
BEN = "Bendigo Advertiser, February 1912: 'Niagara Sensation. Ice Bridge Breaks. Four Persons Drowned'"
AUS = "The Australasian (Melbourne), 10 February 1912: 'Niagara Disaster. Collapse of Ice-Bridge'"
A = "art11661646"; B = "art210299730"; Y = "art113816470"; G = "art89715590"; U = "art143326732"
IMAGES = {
 "cold-open": [c(50140811, crop=ST), trove(A, ARG, "1912-03-19", [0.545, 0.039, 0.665, 0.115], "head"), c(67635781), c(46837713)],
 "winter": [c(50140800, crop=ST), c(50152811, crop=ST), c(50140647, crop=ST), c(50153621, crop=ST), c(85303785, crop=ST), c(10034891, crop=ST),
            c(160694036, match="curtains of icicles"), c(162240646)],
 "bridges": [c(7271909), c(4828873), c(86010452), c(86366262), c(4828246), c(4736340, match="Underground Railroad"), c(158860470, crop=ST, match="Cantilever Bridge"),
             c(7272356), c(7272029), c(80279096, match="From them")],
 "attraction": [c(85635248), c(85635248, D), c(50140852, crop=ST), c(50140873, crop=ST), c(84686697)],
 "winter-1912": [c(50140710, crop=ST), c(80199624), c(47068377), c(97055530), c(7346682, match="Whirlpool Rapids"), c(47001278), c(47001311)],
 "sunday": [trove(G, BEN, "1912-02", [0.142, 0.36, 0.25, 0.445], "body"), c(16082784)],
 "cracks": [trove(A, ARG, "1912-03-19", [0.545, 0.10, 0.665, 0.175], "p1", match="all was merriment"),
            trove(B, ADL, "1912-03-16", [0.445, 0.11, 0.565, 0.165], "p1", match="open water"),
            trove(G, BEN, "1912-02", [0.142, 0.44, 0.25, 0.50], "later", match="cable from Niagara"),
            trove(Y, SYD, "1912-02-06", [0.46, 0.45, 0.575, 0.54], "body", match="mild weather"),
            c(50140825, crop=ST)],
 "three": [trove(A, ARG, "1912-03-19", [0.545, 0.165, 0.665, 0.25], "p1b", match="turned back"),
           trove(B, ADL, "1912-03-16", [0.445, 0.16, 0.565, 0.215], "p1b"),
           c(47004746), c(85263661), c(46837713, D)],
 "watching": [c(18386023), c(18386064), c(4735172), c(85165918)],
 "ropes": [trove(A, ARG, "1912-03-19", [0.545, 0.24, 0.665, 0.30], "p2", match="Firemen"),
           c(67635781, D), c(7272385), c(47001888)],
 "heacock": [trove(A, ARG, "1912-03-19", [0.545, 0.29, 0.665, 0.355], "p2b", match="hand over hand"),
             trove(B, ADL, "1912-03-16", [0.452, 0.515, 0.548, 0.57], "p2"), c(56834559), c(50291517), c(56834559, [0.5, 0.4, 1.8])],
 "stantons": [trove(A, ARG, "1912-03-19", [0.545, 0.35, 0.665, 0.41], "p2c"),
              trove(B, ADL, "1912-03-16", [0.452, 0.565, 0.548, 0.65], "p2b", match="Pathetic"),
              c(4735151), c(7272374)],
 "news": [trove(Y, SYD, "1912-02-06", [0.46, 0.385, 0.575, 0.45], "head"),
          trove(G, BEN, "1912-02", [0.142, 0.36, 0.25, 0.40], "head", match="four people drowned"),
          trove(U, AUS, "1912-02-10", [0.216, 0.693, 0.385, 0.735], "head"),
          trove(U, AUS, "1912-02-10", [0.216, 0.73, 0.385, 0.794], "body"),
          trove(A, ARG, "1912-03-19", [0.545, 0.039, 0.665, 0.115], "head2", match="Argus in Melbourne"),
          trove(B, ADL, "1912-03-16", [0.445, 0.059, 0.565, 0.115], "head", match="Adelaide")],
 "after": [c(49506978), c(49506996), c(47005892)],
 "today": [c(79555120), c(79555127), c(79555162), c(6586356, match="Whirlpool Rapids Bridge"), c(42246485)],
 "closing": [c(50140811, [0.27, 0.5, 1.8]), c(85313111), c(85313111, D)],
}
meta = {
 "title": "The Niagara Ice Bridge, 1912: The Day the Ice Broke Below the Falls",
 "intro_chapter": "Niagara Falls, 4 February 1912",
 "subtitle": "Three people adrift toward the rapids, watched by thousands",
 "slug": "niagara-ice-bridge-1912", "language": "en", "era": [1848, 1940],
 "series": "disaster-changed-the-law",
 "visual_context": "Niagara Falls ice bridge winter 1900s gorge steel bridges",
 "voice": {"backend": "kokoro", "name": "bm_george", "lang": "en-gb", "speed": 0.9},
 "music": {"generate": True, "seed": 1912, "mood": "somber"},
 "thumbnail": {"scene": "cold-open", "style": "color", "image": "commons:50140811", "center": [0.27, 0.5], "text": "left",
               "big": "NIAGARA", "small": "ICE BRIDGE · 1912", "hook": "WHEN THE\nICE BROKE", "small_hook": "Niagara Falls, 4 February 1912"},
 "tags": ["Niagara Falls", "Niagara ice bridge", "ice bridge tragedy", "1912", "Niagara Gorge", "Whirlpool Rapids", "Cantilever Bridge",
          "Eldridge Stanton", "Burrell Heacock", "frozen Niagara Falls", "disaster history", "history documentary", "Archive Tales"],
 "references": [
  "The Argus (Melbourne) 19.03.1912; Express and Telegraph (Adelaide) 16.03.1912; Evening News (Sydney) 6.02.1912; Bendigo Advertiser 02.1912; The Australasian 10.02.1912 (Trove, National Library of Australia)",
  "Wikipedia: Niagara Falls (ice bridge, bridge crossings); Virna Sheard",
 ],
 "summary": ("Every hard winter, ice piled up below Niagara Falls into a bridge from shore to shore, and tourists walked out to the foot of the "
             "frozen falls. On Sunday 4 February 1912 the ice bridge broke. Most people ran to safety, but a young couple from Toronto and a "
             "seventeen-year-old from Ohio, who had turned back to help them, drifted for an hour toward the Whirlpool Rapids while thousands "
             "watched from the bridges and firemen lowered ropes. The story of the ice bridge, the bridges over the gorge, and the day the ice broke."),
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
