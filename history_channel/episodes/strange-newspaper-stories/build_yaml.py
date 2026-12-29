"""Build episodes/strange-newspaper-stories/episode.yaml from script_draft.py (29.12.2026)."""
import sys
from pathlib import Path
import yaml
EP = Path("/opt/kids_channel/history_channel/episodes/strange-newspaper-stories")
sys.path.insert(0, str(EP))
from script_draft import SCENES  # noqa: E402


def c(n, detail=None, **kw):
    d = {"file": f"curid:{n}"}
    if detail: d["detail"] = detail
    d.update(kw); return d


def ia(item, n, title, date, rights, credit, crop=None, detail=None, key="", **kw):
    d = {"file": f"web:ia:{item}-{n}{key}", "image": f"https://archive.org/download/{item}/page/n{n}.jpg",
         "page_url": f"https://archive.org/details/{item}/page/n{n}/mode/1up", "rights": rights,
         "credit": f"{credit}, via Internet Archive", "title": title, "date": date}
    if crop: d["crop"] = crop
    if detail: d["detail"] = detail
    d.update(kw); return d


ST = [0.03, 0.08, 0.5, 0.92]   # left half of a stereo card
D = [0.5, 0.45, 1.6]
def r(ref, **kw): return dict(file=ref, **kw)
IMAGES = {
 "cold-open": [c(66196003), c(12431100), c(67129761), c(65689927), c(87676344), c(67083049)],
 "sun": [c(12431385), r("smithsonian:CHSDM-2EB4DD21C47F2-000001"), r("met:380725", match="Benjamin Day"), r("met:339856"), c(65678634), c(14686205),
         r("smithsonian:CHSDM-119CACB7C6462-000001"), c(12425746, match="Richard Adams Locke"), c(2316453, match="Sir John Herschel"), c(12431622), r("wellcome:svrvve43", match="near Cape Town")],
 "discoveries": [c(71049508, match="On the twenty first"), c(71049508, [0.5, 0.2, 2.2], match="Great Astronomical Discoveries"), c(43901654), r("wellcome:b5tpt52w", match="lens twenty four feet"),
                 r("met:349861"), c(12437346), c(11516836, match="herds of small bison"), c(36196765)],
 "manbats": [c(12431100, match="They averaged four feet"), c(66196003, D), c(67937159), c(12431858), c(67991817, match="largest circulation"), c(67937145), c(65673416)],
 "exposed": [r("met:388214"), c(14685306), c(68181006, match="Journal called the discoveries"), r("europeana:2059209/7306_11306437596_79f247a1e4_o_jpg"),
             c(62656470, match="Herschel learned"), c(9464463), c(62656470, [0.5, 0.35, 1.7], match="I wrote it myself")],
 "giant": [c(67129761, match="huge figure"), c(14692876), c(65689927, match="fifty cents"), c(53652918, match="Andrew Dickson White"), c(10081688, crop=ST),
           c(67129761, [0.45, 0.55, 1.7], match="An air of great solemnity"), c(65689927, [0.5, 0.35, 1.8], match="hardly spoke")],
 "believers": [r("smithsonian:NPG-NPG_78_173"), c(10081731, crop=ST), c(10081654, crop=ST), c(78164479, match="James Hall"), c(47494436, match="never been more discouraged"), c(14613262)],
 "gypsum": [c(1550228, match="Othniel Marsh"), c(11091171), c(49413942, crop=ST, match="Fort Dodge"), c(48713117, match="carved in Chicago"), c(47171464), c(49413952)],
 "barnum": [c(11193390, match="P. T. Barnum"), c(47588143), c(60860243, match="sucker born"), c(48340141), r("met:2961"), r("smithsonian:NPG-NPG_78_227Barnum-000001"), c(175708683, match="Cooperstown")],
 "meat": [c(194437683), c(31905257), c(43954063), c(69655281, match="Louisville")],
 "whatfell": [c(43343204, match="Under the microscope"), c(43780658), c(41808825), c(43330820, match="vultures")],
 "airship": [r("smithsonian:SIL-SIL40-0151-01_crop"), c(67083049, match="secret inventors"), c(162265931)],
 "aurora": [c(87676344), c(38110685)],
 "why": [r("met:662131", match="sold more copies"), c(60851495, match="telegraph"), c(86184895), r("met:368962"), r("europeana:9200579/y8hk9829"), c(15804856, match="flying machines")],
 "today": [c(50025105, crop=ST), c(75148209, match="two brothers from Ohio"), c(33893832, match="slow to believe")],
 "closing": [c(90269390), c(12437388), c(183045763, match="Every age since")],
}
CAND = {
 "sun": ["New York City 1830s street", "Benjamin Day The Sun newspaper", "penny press newspaper 1835", "New York City Hall Park 1830s"],
 "discoveries": ["large telescope 1830s", "moon map 1830s engraving", "Cape of Good Hope 1830s"],
 "exposed": ["New York Herald 1835", "James Gordon Bennett", "New York newspaper office 1830s"],
 "giant": ["Cardiff Giant", "petrified man 1869", "Cardiff New York"],
 "believers": ["Syracuse New York 1860s", "James Hall geologist", "Andrew Dickson White"],
 "gypsum": ["gypsum quarry Iowa", "Fort Dodge Iowa 1870s", "Chicago 1868"],
 "barnum": ["P. T. Barnum", "Barnum's American Museum", "Barnum circus poster"],
 "meat": ["Kentucky farm 1870s", "Bath County Kentucky", "soap making farm 19th century", "Kentucky 1876"],
 "whatfell": ["turkey vulture engraving", "black vulture illustration", "microscope 1870s", "Louisville 1876"],
 "airship": ["airship 1896 newspaper drawing", "mystery airship 1897", "airship 1890s", "Sacramento 1890s", "Frank Reade airship"],
 "aurora": ["Texas windmill 1890s", "Fort Worth 1890s", "Dallas 1897", "Texas small town 1890s"],
 "why": ["telegraph 19th century", "dinosaur skeleton 1880s", "flying machine 1890s", "Lilienthal glider"],
 "today": ["Wright brothers 1903 first flight", "Cooperstown New York", "The Sun newspaper building New York"],
}
meta = {
 "title": "The Strangest Stories Ever Printed: Men on the Moon, a Stone Giant, Meat From the Sky and a Texas Airship",
 "intro_chapter": "American newspapers, 1835 - 1897",
 "subtitle": "The Great Moon Hoax, the Cardiff Giant, the Kentucky meat shower and the airship of 1897",
 "slug": "strange-newspaper-stories", "language": "en", "era": [1830, 1905],
 "visual_context": "19th century American newspapers engravings hoax",
 "voice": {"backend": "kokoro", "name": "bm_george", "lang": "en-gb", "speed": 0.9},
 "music": {"generate": True, "seed": 1835, "mood": "curious"},
 "thumbnail": {"scene": "manbats", "style": "color", "image": "commons:66196003", "center": [0.4, 0.45], "text": "left",
               "big": "MEN ON THE MOON", "small": "NEW YORK · 1835", "hook": "THEY\nBELIEVED IT", "small_hook": "The strangest stories ever printed"},
 "tags": ["Great Moon Hoax", "Cardiff Giant", "Kentucky meat shower", "mystery airship 1897", "Aurora Texas", "newspaper hoaxes", "The Sun 1835",
          "P. T. Barnum", "Richard Adams Locke", "19th century history", "strange history", "history documentary", "Archive Tales"],
 "references": [
  "Frank M. O'Brien, The Story of the Sun (Munsey's Magazine / book, 1918); R. A. Locke, The Moon Hoax (New York: W. Gowans, 1859)",
  "Autobiography of Andrew Dickson White, vol. 2 (1905): The Cardiff Giant, a chapter in the history of human folly",
  "New York Times, 10 March 1876: Flesh Descending in a Shower (text via Wikisource)",
  "Wikipedia: Great Moon Hoax; Cardiff Giant; Kentucky meat shower; Mystery airship; Aurora, Texas UFO incident; The Sun (New York City)",
 ],
 "summary": ("Four of the strangest stories ever printed in American newspapers: the Sun's 1835 report of winged men on the Moon, the stone giant dug "
             "up in Cardiff, New York in 1869, the meat that fell from a clear sky in Kentucky in 1876, and the airship that hit a windmill in Aurora, "
             "Texas in 1897. Who was behind them, how they were exposed, and why so many people believed."),
}
scenes = []
for sid, ch, date, txt in SCENES:
    s = {"id": sid}
    if ch: s["chapter"] = ch
    if date: s["date"] = date
    s["narration"] = txt.strip(); s["images"] = IMAGES.get(sid, [])
    if sid in CAND: s["candidates"] = CAND[sid]
    if sid == "cold-open": s["montage"] = True
    scenes.append(s)
meta["scenes"] = scenes
(EP / "episode.yaml").write_text(yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=200))
print(sum(len(s["images"]) for s in scenes), "image entries")
