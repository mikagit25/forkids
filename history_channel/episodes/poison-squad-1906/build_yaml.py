"""Build episodes/poison-squad-1906/episode.yaml from script_draft.py (29.12.2026)."""
import sys
from pathlib import Path
import yaml
EP = Path("/opt/kids_channel/history_channel/episodes/poison-squad-1906")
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


B84 = "influenceoffoodp84wile"; GAF = "greatamericanfra00adamiala"
B84T = "H. W. Wiley, 'Influence of Food Preservatives and Artificial Colors on Digestion and Health. I. Boric Acid and Borax', USDA Bureau of Chemistry Bulletin 84, Part I"
GAFT = "Samuel Hopkins Adams, 'The Great American Fraud' (reprinted from Collier's Weekly, 1905-1907)"
PDG = "Public domain (US Government publication, 1904)"; PDA = "Public domain (published 1905-1907, US)"
def b84(n, **kw): return ia(B84, n, B84T, "1904", PDG, "U.S. Department of Agriculture", **kw)
def gaf(n, **kw): return ia(GAF, n, GAFT, "1907", PDA, "American Medical Association / Collier's", **kw)

D = [0.5, 0.45, 1.6]
SQ = 51272647      # Wiley & Poison Squad (FDA)
LET = 51272748     # Poison Squad with letter
SLO = 51272782     # slogan sign
DL = 51272700      # Collier's Death's Laboratory
ST = [0.03, 0.08, 0.5, 0.92]   # left half of a stereo card
def w(x, **kw): return dict(file=f"wellcome:{x}", **kw)
def dp(x, **kw): return dict(file=f"dpla:{x}", **kw)
B84V = "influenceoffoodp84wile_3"
IMAGES = {
 "cold-open": [c(SQ), c(LET, crop=[0.0, 0.0, 0.62, 1.0]), c(SLO), c(DL), c(43498915), c(90013862)],
 "cities": [c(4865538), c(58945933), c(30886509), c(68026578), dp("aa1e00664e50a9d87f66ef58d21a8ade", crop=ST), b84(10, match="almost without taste or odor"),
            c(529995), c(58945933, [0.35, 0.5, 1.8]), c(107250344), c(43472009, match="Formaldehyde went into milk")],
 "medicines": [c(65903095), c(205163288), c(203872256), w("kjse2u6g"), w("eajcbjkh", match="mostly alcohol"), c(108917074), c(108918456),
               c(159040457), c(108918479), c(44019903), gaf(12), c(76440609, match="Mrs. Winslow's"), c(66555874, match="calm mother")],
 "wiley": [c(67377733), c(23063801), c(33628033), c(21013598), c(68098229), c(33628044), c(66943659), c(23063801, D)],
 "table": [b84(4), b84(6), b84(14, match="fill out a form"), c(98325268), c(65902256), b84(16, match="Twelve were chosen"), b84(16, detail=[0.5, 0.15, 2.0], match="first of December 1902")],
 "basement": [c(SQ), b84(17, match="The menu changed"), c(65903121), c(65903121, [0.6, 0.45, 1.8]), c(SQ, D, match="Everything the men ate"), c(SQ, [0.25, 0.45, 1.9]), b84(22, match="A doctor from")],
 "squad": [c(LET, crop=[0.0, 0.0, 0.62, 1.0]), c(LET, crop=[0.47, 0.6, 1.0, 1.0], match="Philadelphia"), c(SLO, match="None but the brave"), c(SLO, [0.5, 0.3, 2.0])],
 "borax": [b84(18, match="five series"), b84(20), dp("4a0c070bf71dc14592745104f949f08c"), b84(256, match="lost their appetite"), c(51272845), c(51272845, [0.5, 0.65, 1.9]), b84(258, match="disturbances of appetite"),
           w("a2sahwbs", match="Over the next years")],
 "milk": [c(164190284), c(43976970), c(42516557), c(164190284, [0.7, 0.45, 1.8]), ia(B84V, 4, "H. W. Wiley, Bulletin 84, Part V: Formaldehyde", "1908", PDG.replace("1904", "1908"), "U.S. Department of Agriculture", match="issued in December 1908"),
          c(66724530, match="infants and children")],
 "fraud": [c(DL, match="Death's Laboratory"), gaf(6), gaf(8, match="Gullible America"), c(52183982), c(36561826), c(77763912), gaf(45, match="lay like the dead"), c(47456884, match="Adams named")],
 "press": [gaf(10, match="red letters"), gaf(11, match="facsimile"), c(20017479), c(33585144), gaf(14), gaf(11, detail=[0.5, 0.45, 1.8])],
 "jungle": [c(65795481), c(39416635), c(101218842), c(90013862, match="The Jungle"), c(20989954), c(22954134), w("dys2nja8", match="reminded Roosevelt"), c(67342562)],
 "law": [c(131976957), c(42614275), c(67741270, match="Roosevelt signed"), c(68008113), c(23075248), c(155407022), c(67735964, match="seized and destroyed"), w("hxs8wpqk", match="Enforcement went")],
 "labels": [gaf(162, match="Piso's"), gaf(162, detail=[0.5, 0.35, 1.8], match="cannabis and chloroform"), gaf(163, match="kept its morphine"), c(43498915, match="guaranteed under"), w("f235etkf"), w("vsvtde7y", match="parents could now read")],
 "fall": [c(66845677, match="Ira Remsen"), c(174081372), c(155571584), c(117334678), c(155524113, match="resigned"), c(66468577), c(156045649), c(36443431, match="Good Housekeeping"), c(156053272), c(67120841), c(33628154, match="died at his home")],
 "today": [c(67735925), c(65903114), c(33628042), c(33628168), c(51272747), c(66440051, match="Today almost every package"), c(53426065), c(37990938)],
 "closing": [c(65902276), c(65902276, [0.5, 0.3, 1.8]), c(31224088), c(31224088, [0.5, 0.3, 1.8], match="young government clerks")],
}
CAND = {
 "cities": ["city market 1900", "milk wagon delivery 1900s", "canned food factory 1900"],
 "medicines": ["patent medicine advertisement", "patent medicine bottle 19th century", "soothing syrup advertisement", "medicine trade card"],
 "milk": ["milk delivery wagon 1905", "dairy milk bottles 1900s", "milk inspection laboratory 1900s", "pure milk station 1900s"],
 "jungle": ["Chicago stockyards packing house 1905", "Upton Sinclair 1906", "meat packing workers Chicago 1900s"],
 "law": ["Theodore Roosevelt signing bill", "United States Capitol 1906", "Congress 1906"],
 "today": ["Food and Drug Administration 1930s", "food inspector 1910s", "grocery store 1920s"],
 "borax": ["Bureau of Chemistry laboratory 1900s", "chemistry laboratory 1905"],
}
meta = {
 "title": "The Poison Squad: The Men Who Ate Poison So America Could Read the Label",
 "intro_chapter": "Washington, December 1902",
 "subtitle": "Harvey Wiley, patent medicines, and the Pure Food and Drug Act of 1906",
 "slug": "poison-squad-1906", "language": "en", "era": [1845, 1938],
 "series": "disaster-changed-the-law",
 "visual_context": "United States 1900s Bureau of Chemistry laboratory patent medicine advertisements Washington",
 "voice": {"backend": "kokoro", "name": "bm_george", "lang": "en-gb", "speed": 0.9},
 "music": {"generate": True, "seed": 1906, "mood": "curious"},
 "thumbnail": {"scene": "cold-open", "style": "color", "image": f"commons:{SQ}", "center": [0.5, 0.5], "text": "left",
               "big": "POISON SQUAD", "small": "WASHINGTON · 1902", "hook": "THEY ATE\nTHE POISON", "small_hook": "The men who tested food preservatives on themselves"},
 "tags": ["Poison Squad", "Harvey Wiley", "Pure Food and Drug Act", "1906", "patent medicine", "The Great American Fraud", "Samuel Hopkins Adams",
          "Mrs. Winslow's Soothing Syrup", "borax", "food preservatives", "FDA history", "The Jungle", "Progressive Era", "history documentary", "Archive Tales"],
 "references": [
  "H. W. Wiley, USDA Bureau of Chemistry Bulletin 84, Part I: Boric Acid and Borax (1904); Part V: Formaldehyde (1908)",
  "Samuel Hopkins Adams, The Great American Fraud (Collier's Weekly 1905-1906; AMA reprint 1907)",
  "Wikipedia: Harvey Washington Wiley; Pure Food and Drug Act; Patent medicine; Mrs. Winslow's Soothing Syrup",
  "FDA History Office photographs (via Wikimedia Commons)",
 ],
 "summary": ("In December 1902 twelve young government clerks sat down to dinner in the basement of the Bureau of Chemistry in Washington "
             "and swallowed capsules of borax, the preservative in America's meat and butter. The newspapers called them the Poison Squad. "
             "With Harvey Wiley's table trials, Samuel Hopkins Adams's exposé of patent medicines and Upton Sinclair's The Jungle, "
             "America got its first great food and drug law in 1906: let the label tell."),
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
