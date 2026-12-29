"""Build episodes/knickerbocker-theatre-1922/episode.yaml from script_draft.py (28.12.2026)."""
import sys
from pathlib import Path

import yaml

EP = Path("/opt/kids_channel/history_channel/episodes/knickerbocker-theatre-1922")
sys.path.insert(0, str(EP))
from script_draft import SCENES  # noqa: E402


def c(n, detail=None, **kw):
    d = {"file": f"curid:{n}"}
    if detail:
        d["detail"] = detail
    d.update(kw)
    return d


D = [0.5, 0.45, 1.6]


def npc(n, title, date, crop=None, detail=None, key=None, **kw):
    """LoC National Photo Company Collection, picked by Chrome into loc_exchange/inbox (29.12.2026)."""
    d = {"file": f"loc:npcc{n}" + (f"#{key}" if key else ""), "image": f"https://tile.loc.gov/storage-services/service/pnp/npcc/{n // 1000 * 1000:05d}/{n:05d}v.jpg",
         "page_url": f"https://www.loc.gov/pictures/search/?q=npcc.{n:05d}", "rights": "No known restrictions on publication.",
         "title": title, "date": date}
    if crop: d["crop"] = crop
    if detail: d["detail"] = detail
    d.update(kw)
    return d


LAYOUT = "Crandall theatres advertisement, 1925 (National Photo Company, Library of Congress)"


def paper(pid, title, date, crop, detail=None):
    d = {"file": f"web:texashistory:metapth{pid}", "image": "https://texashistory.unt.edu/",
         "page_url": f"https://texashistory.unt.edu/ark:/67531/metapth{pid.split('#')[0]}/",
         "rights": "Public domain (published 1922)", "credit": "The Portal to Texas History (UNT Libraries)",
         "title": title, "date": date, "crop": crop}
    if detail:
        d["detail"] = detail
    return d


def ABILENE(crop, t, key):
    return paper("317090#" + key, t, "1922-01-29", crop)


def HOUSTON(crop, t, key, **k):
    return paper("610089#" + key, t, "1922-01-30", crop, **k)


def FWP(crop, t, key, **k):
    return paper("1545599#" + key, t, "1922-01-30", crop, **k)


NIGHT = {"file": "web:commons:67740553",
         "image": "https://upload.wikimedia.org/wikipedia/commons/b/bd/Knickerbocker_Theatre%2C_Wash.%2C_D.C.%2C_Oct.%2C_1917_LCCN2016852565.tif",
         "page_url": "https://commons.wikimedia.org/wiki/File:Knickerbocker_Theatre,_Wash.,_D.C.,_Oct.,_1917_LCCN2016852565.tif",
         "rights": "Public domain", "title": "Crandall's Knickerbocker Theatre at night, Washington, October 1917",
         "date": "1917-10", "credit": "National Photo Company Collection, Library of Congress, via Wikimedia Commons"}

IMAGES = {
    "cold-open": [c(67862022), c(67620956), ABILENE([0.0, 0.0, 1.0, 0.14], "Abilene Daily Reporter, 29 January 1922: 'Snow crushes roof of theater and many die'", "head"),
                  c(67620968), c(67740532)],
    "palace": [npc(33213, "Crowds in line at Crandall's Metropolitan, Washington, 1918", "1918"),
               npc(15137, "Harry M. Crandall, from a 1925 advertisement for his theatres", "1925", crop=[0.43, 0.12, 0.65, 0.31], match="Harry Crandall", key="portrait"),
               npc(33037, "Crandall's Theater, 9th and E Streets, Washington, 1918", "1918", match="first small theatre"),
               npc(33082, "Crandall's Apollo, Washington, 1918", "1918", match="bought and rebuilt"),
               npc(33035, "Crandall's Savoy, Washington, 1918", "1918"),
               npc(33346, "Crandall's Metropolitan, 24 June 1919", "1919-06-24", match="eighteen theatres"),
               npc(29249, "Crandall's Savoy, interior, 1920", "1920", match="community centres"),
               npc(29250, "Crandall's Savoy summer garden, 1920", "1920"),
               npc(29244, "Crandall's Savoy, lobby, 1920", "1920"),
               NIGHT, dict(NIGHT, detail=[0.5, 0.5, 1.5]), c(67740508), c(67740508, D), c(67740532, [0.5, 0.55, 1.5])],
    "roof": [c(67621258), c(67621258, [0.5, 0.35, 1.7]), c(67620928), c(67620928, D), c(67018305)],
    "storm": [c(30734718), c(30734716), c(67861732), c(67861758), c(67861713), c(67861801), c(67861788),
              c(67861837), c(67861845), c(67861782), c(67861815), c(67861765), c(67861722), c(67861796)],
    "evening": [c(67018720), c(67018720, D), c(67018129), c(67018129, D), c(67018800), c(67018800, D)],
    "collapse": [c(66612834), HOUSTON([0.785, 0.27, 1.0, 0.62], "Houston Post, 30 January 1922: Representative Smithwick's account from the balcony", "smithwick"),
                 c(67621241), c(67621241, D), c(67018374), c(67018656), c(67018656, D), c(67861897), c(46533403), c(23522813)],
    "rescue": [c(67620932), c(67620932, D), c(67018179), c(67018255), c(67018234), c(67018445), c(67018580)],
    "night": [c(67018515), c(67018515, D), c(67018766), c(67018766, D), c(67018462), c(67018334), c(66659336, match="Christian Science church")],
    "news": [ABILENE([0.69, 0.10, 1.0, 0.25], "Abilene Daily Reporter, 29 January 1922: 'Washington theater collapses'", "col"),
             HOUSTON([0.0, 0.0, 1.0, 0.11], "Houston Post, 30 January 1922: '90 known dead in theater collapse'", "head"),
             HOUSTON([0.785, 0.07, 1.0, 0.27], "Houston Post, 30 January 1922: 'Hundred injured swells toll of disaster from snow-laden roof crash'", "injured"),
             paper("1465432", "Austin American, 30 January 1922: 'Death toll of theatre exceeds 100'", "1922-01-30", [0.0, 0.0, 1.0, 0.13]),
             FWP([0.0, 0.08, 1.0, 0.27], "Fort Worth Press, 30 January 1922: 'Congress asked to probe theater tragedy'", "head"),
             paper("1406873", "Marshall Morning News, 31 January 1922: 'Senate investigation begins'", "1922-01-31", [0.78, 0.10, 1.0, 0.27]),
             c(140608570)],
    "victims": [HOUSTON([0.585, 0.22, 0.785, 0.75], "Houston Post, 30 January 1922: the first list of the dead", "list"),
                HOUSTON([0.585, 0.22, 0.785, 0.75], "Houston Post, 30 January 1922: the first list of the dead", "list", detail=[0.5, 0.22, 3.2]),
                c(67620968, D)],
    "city": [c(67862122), c(67862122, D), c(67861855), c(67861876)],
    "why": [FWP([0.55, 0.14, 1.0, 0.27], "Fort Worth Press, 30 January 1922: 'Fraud by builders held as cause of catastrophe'", "fraud"),
            FWP([0.55, 0.14, 1.0, 0.27], "Fort Worth Press, 30 January 1922: 'Fraud by builders held as cause of catastrophe'", "fraud", detail=D),
            c(67620978), c(67620978, D)],
    "blame": [c(67622191), c(67622191, D),
              paper("1546822", "Fort Worth Press, 15 February 1922: 'Indict nine in Knickerbocker movie disaster'", "1922-02-15", [0.275, 0.37, 0.41, 0.62]),
              paper("1546822", "Fort Worth Press, 15 February 1922: 'Indict nine in Knickerbocker movie disaster'", "1922-02-15", [0.275, 0.37, 0.41, 0.62], detail=[0.5, 0.3, 2.6]),
              c(67622191, [0.4, 0.5, 2.2]), c(67450228, match="the Tivoli"), c(67450228, [0.5, 0.45, 1.6]), c(160108528, match="Thomas Lamb"), c(160108528, [0.5, 0.35, 1.6]),
              npc(15137, LAYOUT, "1925", crop=[0.1, 0.05, 0.92, 0.93], match="Stanley", key="ad"), npc(15137, LAYOUT, "1925", crop=[0.1, 0.05, 0.92, 0.93], key="ad", detail=[0.47, 0.38, 2.2])],
    "lesson": [c(43911350, match="Pemberton Mill"), c(43911350, [0.5, 0.5, 1.5]), c(34101501), c(34101501, D)],
    "closing": [c(67861829), c(67861820), npc(15137, "Crandall's Ambassador, 18th Street and Columbia Road, on the site of the Knickerbocker (1925 advertisement)", "1925", crop=[0.39, 0.705, 0.62, 0.875], match="Ambassador", key="ambassador"),
                c(100429899), c(67861809), c(30735149, match="Every winter")],
}

meta = {
    "title": "The Knickerbocker Theatre Disaster, 1922: The Snowstorm That Brought Down a Roof",
    "intro_chapter": "Washington, 28 January 1922",
    "subtitle": "The worst disaster in the history of Washington, and what engineers learned from it",
    "slug": "knickerbocker-theatre-1922",
    "language": "en",
    "era": [1910, 1930],
    "series": "disaster-changed-the-law",
    "visual_context": "Washington DC 1922 Knickerbocker Theatre roof collapse snowstorm",
    "voice": {"backend": "kokoro", "name": "bm_george", "lang": "en-gb", "speed": 0.9},
    "music": {"generate": True, "seed": 1922, "mood": "somber"},
    "content_warning": True,
    "thumbnail": {"scene": "cold-open", "style": "color", "image": "commons:67620968", "center": [0.5, 0.45], "text": "left",
                  "big": "KNICKERBOCKER", "small": "WASHINGTON · 1922", "hook": "WHEN THE\nROOF FELL", "small_hook": "Knickerbocker Theatre, 1922"},
    "tags": ["Knickerbocker Theatre", "Knickerbocker Theatre disaster", "Knickerbocker storm", "1922 blizzard",
             "Washington DC history", "roof collapse", "snow load", "building codes", "engineering failure",
             "Harry Crandall", "Reginald Geare", "1922", "disaster history", "history documentary", "Archive Tales"],
    "references": [
        "Abilene Daily Reporter 29.01.1922; Houston Post, Austin American, Fort Worth Press 30.01.1922; Marshall Morning News 31.01.1922; Fort Worth Press 15.02.1922 (The Portal to Texas History)",
        "National Photo Company Collection, Library of Congress (photographs 1917-1922)",
        "Wikipedia: Knickerbocker Theatre (Washington, D.C.); January 1922 North American blizzard; Harry M. Crandall; Reginald Geare",
    ],
    "summary": ("On the night of 28 January 1922, after the deepest snowfall in Washington's records, the flat roof of "
                "Harry Crandall's Knickerbocker Theatre collapsed onto the audience. 98 people died. The story of the "
                "movie palace, the storm, the eyewitness in the balcony, the rescue, the first reports, the coroner's "
                "jury that charged nine men, and what engineers learned about snow on roofs."),
}

scenes = []
for sid, ch, date, txt in SCENES:
    s = {"id": sid}
    if ch:
        s["chapter"] = ch
    if date:
        s["date"] = date
    s["narration"] = txt.strip()
    s["images"] = IMAGES.get(sid, [])
    if sid == "cold-open":
        s["montage"] = True
    scenes.append(s)
meta["scenes"] = scenes
(EP / "episode.yaml").write_text(yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=200))
print(sum(len(s["images"]) for s in scenes), "image entries")
