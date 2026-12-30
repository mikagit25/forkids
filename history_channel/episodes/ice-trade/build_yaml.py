"""Build episodes/ice-trade/episode.yaml from script_draft.py (30.12.2026)."""
import sys
from pathlib import Path
import yaml
EP = Path("/opt/kids_channel/history_channel/episodes/ice-trade")
sys.path.insert(0, str(EP))
from script_draft import SCENES  # noqa: E402


def c(n, detail=None, **kw):
    d = {"file": f"curid:{n}"}
    if detail: d["detail"] = detail
    d.update(kw); return d


ST = [0.03, 0.08, 0.5, 0.92]   # left half of a stereo card
D = [0.5, 0.45, 1.6]
def m(n, **kw): return dict(file=f"met:{n}", **kw)
def w(x, **kw): return dict(file=f"wellcome:{x}", **kw)
TUDOR, ROCK45, KNICK46, CALC_IH, WENHAM45, JAMAICA = 40010498, 65665385, 65665345, 15060256, 113278615, 68053789
IMAGES = {
 "cold-open": [c(TUDOR), c(ROCK45), c(CALC_IH), c(WENHAM45), c(JAMAICA), c(7463993, crop=ST), c(KNICK46), c(8110783)],
 "before": [c(4103608), c(12504041), m(370815), c(85021651, match="In India"), c(85021651, [0.5, 0.55, 1.7], match="soft and slushy")],
 "tudor": [c(TUDOR), c(67016736, match="William Tudor"), c(TUDOR, [0.5, 0.3, 2.0]), c(8110783, match="State Street"), c(31186666), m(6532), c(31186666, [0.5, 0.5, 1.8], match="voyage to Cuba"),
           m(6532, detail=[0.5, 0.5, 1.7]), c(66085105, match="Ice House Diary")],
 "martinique": [c(158649378, match="brig Favorite"), c(12474591), c(165130008, match="reached Martinique"), c(167648368),
                c(167648368, [0.5, 0.6, 1.8], match="no ice house"), c(67134251, match="sold what he could")],
 "debt": [c(1083099, match="embargo"), c(140611633), c(1083099, [0.5, 0.4, 1.8], match="debtors' prison"), c(66369610, match="Havana"),
          c(66369610, [0.65, 0.45, 2.0], match="double-walled")],
 "sawdust": [c(68417277, match="sawmills"), c(173349454), c(19361143, match="months in an ice house"), c(18998761, match="enslaved"),
             c(68417277, [0.5, 0.5, 1.8], match="twenty-five cents"), c(19361143, [0.5, 0.6, 1.8], match="three thousand tons")],
 "wyeth": [c(65609860, match="Nathaniel Jarvis Wyeth"), c(69746295, match="Fresh Pond"), c(92360531), c(7463982, crop=ST, match="drawn by a horse"), c(44091253, match="grid"),
           c(7463976, crop=ST), c(39285044, match="almost every device"), c(366812, match="thirty cents"), c(7463993, crop=ST, match="Square blocks")],
 "calcutta": [m(391844, match="sixteen thousand miles"), m(287824, match="Hooghly"), m(287616), m(822743, match="hoax"),
              c(86412438, match="silver cup"), c(86412438, [0.5, 0.4, 1.8]), c(CALC_IH, match="stone ice house"), c(CALC_IH, [0.5, 0.5, 1.7]),
              m(287612, match="two hundred thousand")],
 "walden": [c(16429985, match="Walden Pond"), c(24948639, match="Thoreau"), c(68192087), c(KNICK46, match="a hundred Irishmen"),
            c(KNICK46, [0.5, 0.6, 2.0]), c(19126468, match="a thousand tons"), c(ROCK45, match="thirty five feet"),
            c(ROCK45, [0.3, 0.45, 2.0], match="blue fort"), c(2226804, match="Thus it appears"), c(47052413, match="drink at my well")],
 "wenham": [c(WENHAM45), c(WENHAM45, [0.5, 0.5, 1.8], match="unusually pure"), c(67656684, match="never took to iced drinks"),
            c(67656698), c(19299434, match="Norway"), c(42892443, match="wooden sailing ships")],
 "harvest": [c(134767694, match="winter industry"), c(19077343, match="foot and a half"), c(7463887, crop=ST, match="a marker"),
             c(134840751, match="long saws"), c(39284966, match="Elevators"), c(44094133), c(67066538, match="Hudson River"),
             c(134767696, match="Kennebec"), c(19077343, [0.3, 0.6, 2.0], match="quietest season")],
 "cities": [c(JAMAICA, match="biggest customers"), c(157173742, match="fifteen hundred wagons"), c(JAMAICA, [0.45, 0.5, 1.8], match="leather apron"),
            c(83261707, match="icebox"), c(67868313, match="Brewers"), c(182958695), c(43918154, match="necessity"), c(9396005)],
 "railroad": [w("w4xkttdy", match="slaughterhouses of Chicago"), c(154935652, match="by the 1870s"),
              dict(file="europeana:2059209/3819_11230229645_005b8e5054_o_jpg", match="Gustavus Swift"), c(43941181, match="icing stations"),
              c(154935652, [0.5, 0.6, 1.8], match="fifteen thousand tons"), c(65816408, match="ninety thousand men")],
 "famine": [c(155396202, match="open winter"), c(155396202, [0.5, 0.35, 1.8], match="ice famines"), c(66880553, match="Charles W. Morse"),
            c(66880553, [0.5, 0.35, 2.0], match="American Ice Company"), c(66823002, match="Ice Trust")],
 "machines": [c(36634993, match="machines were coming"), c(113227528, match="plant ice"),
              c(17409967, match="By 1914"), c(61871213, match="electric refrigerators"), c(61871236)],
 "today": [c(123583600, match="Madras"), c(175827373, match="Vivekanandar Illam"), c(92413559, match="Fresh Pond"),
           c(47052372, match="Walden Pond is a state reservation"), c(17160684, match="the last horse")],
 "closing": [c(133123600), c(1931316, match="halfway around the world"), c(17418385, match="melted away"),
             c(17160161, match="cold in the middle of summer")],
}
CAND = {
 "cold-open": ["ice harvesting 19th century", "Frederic Tudor", "ice cutting pond engraving", "Tudor ice"],
 "before": ["ice house 18th century", "icehouse England estate", "ice pit", "Yakhchal"],
 "tudor": ["Frederic Tudor", "Boston 1800s engraving", "State Street Boston 1801", "William Tudor"],
 "martinique": ["brig 1800s ship painting", "Martinique Saint-Pierre 19th century", "Saint-Pierre Martinique engraving"],
 "debt": ["Havana harbour 1800s", "Havana 1820 engraving", "Boston Gazette 1806", "embargo act 1807 cartoon"],
 "sawdust": ["sawmill 19th century", "New Orleans 1840 levee", "Charleston 1830s", "Havana 1830s"],
 "wyeth": ["Nathaniel Jarvis Wyeth", "ice plow", "ice marker horse", "Fresh Pond Cambridge"],
 "calcutta": ["Calcutta 1830s", "Hooghly river ships 1830s", "Calcutta ice house", "Vivekanandar Illam", "East Indiaman ship"],
 "walden": ["Walden Pond", "Henry David Thoreau", "Thoreau cabin", "Walden 1854 title page", "ice harvest Walden"],
 "wenham": ["Wenham Lake ice", "Wenham Lake Ice Company", "Illustrated London News 1845 ice", "Norway ice export"],
 "harvest": ["ice harvesting Hudson River", "ice harvest Kennebec", "ice house Rockland Lake", "cutting ice horses", "ice harvesting 1900 photograph"],
 "cities": ["iceman delivering ice", "ice wagon", "icebox advertisement", "Knickerbocker Ice Company"],
 "railroad": ["refrigerator car 19th century", "Swift refrigerator car", "Union Stock Yards Chicago 1880s", "icing station railroad"],
 "famine": ["ice famine 1890", "Charles W. Morse", "American Ice Company", "ice trust cartoon 1900", "Robert Van Wyck"],
 "machines": ["ice making machine 19th century", "James Harrison ice machine", "ice plant 1900 photograph", "electric refrigerator 1930s advertisement"],
 "today": ["Vivekanandar Illam", "Fresh Pond Reservation", "Walden Pond", "Beacon Street Boston 19th century", "icebox antique"],
 "closing": ["ice harvesting", "ice cutting pond", "ice house"],
}
meta = {
 "title": "The Ice King: How a Boston Merchant Sold Winter to the World",
 "intro_chapter": "Boston, February 1806",
 "subtitle": "Frederic Tudor and the frozen water trade, 1806-1930s",
 "slug": "ice-trade", "language": "en", "era": [1780, 1940],
 "visual_context": "19th century ice harvesting New England ponds sailing ships ice houses icemen",
 "voice": {"backend": "kokoro", "name": "bm_george", "lang": "en-gb", "speed": 0.9},
 "music": {"generate": True, "seed": 1806, "mood": "curious"},
 "thumbnail": {"scene": "cold-open", "style": "color", "center": [0.5, 0.5], "text": "left",
               "big": "THE ICE KING", "small": "BOSTON · 1806", "hook": "HE SOLD\nWINTER", "small_hook": "Ice from Boston ponds to Calcutta"},
 "tags": ["Frederic Tudor", "Ice King", "ice trade", "frozen water trade", "ice harvesting", "Walden Pond", "Thoreau", "Nathaniel Wyeth",
          "Calcutta 1833", "iceman", "icebox", "refrigerator car", "ice famine", "Ice Trust", "history documentary", "Archive Tales"],
 "references": [
  "Henry David Thoreau, Walden (1854), 'The Pond in Winter'",
  "Wikipedia: Frederic Tudor; Ice trade; Nathaniel Jarvis Wyeth; Fresh Pond; Charles W. Morse; Vivekanandar Illam",
  "Lewis P. Simpson, 'Boston Ice and Letters in the Age of Jefferson' (American Studies) - Ice House Diary",
 ],
 "summary": ("In 1806 a young Boston merchant sent a ship full of pond ice to the Caribbean, and the town laughed. "
             "Frederic Tudor went through melted cargoes, debtors' prison and price wars, and within thirty years his ice reached Havana, "
             "New Orleans and Calcutta. Thoreau watched it cut from Walden Pond; icemen carried it up the stairs of every city; "
             "refrigerator cars carried Chicago beef east on it. Then the machines came, and the frozen water trade melted away."),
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
print(sum(len(s["images"]) for s in scenes), "image entries", len(scenes), "scenes")
