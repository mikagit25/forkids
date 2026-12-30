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


IMAGES = {}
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
