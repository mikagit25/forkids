"""Archive Tales: one list of every episode and what it still needs -> PIPELINE.md.

    .venv/bin/python status.py            # writes PIPELINE.md and prints it

Owner 16.12.2026: new topics kept pushing older, half-finished episodes aside. This file is the single
order of work for the server and for Chrome. Finish episodes from the top before starting new topics.

Shortfall is an estimate (≈ 1 photo per 6.5 s of narration at 130 words/min, quote/stat/map cards count
as a photo); `framing` gives the exact numbers. Priority comes from PRIORITY below, then readiness.
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
EP = ROOT / "episodes"

# Order of work agreed with the owner (recognisable topics first, then the rest). Edit here, not in PIPELINE.md.
PRIORITY = [
    "bogd-khan-living-buddha",   # owner 2.01.2027: special case, free slot 9.01.2027
    "troy-schliemann", "eastland-1915", "britannic-1916", "jack-the-ripper",
    "azorian", "lindbergh-1927", "tesla-life", "mahdi-sudan-1885", "peshtigo-1871",
]
SKIP = {"1918-flu"}          # kept only for comparison (auto vs hand-picked)

# New topics agreed with the owner, started only when the episodes above wait only for Chrome (target date, why)
PLANNED = [
    ("iroquois-theater-1903", "by 30.12.2026 (anniversary; owner 26.12)", "Disaster that changed the law #1: Iroquois Theatre fire, exit signs, panic bar"),
    ("collinwood-school-1908", "by 4.03.2027 (owner 26.12)", "Disaster that changed the law: Collinwood school fire -> school fire drills"),
    ("knickerbocker-theatre-1922", "by 28.01.2027 (owner 26.12)", "Disaster that changed the law: roof collapse under snow -> snow-load codes"),
    ("niagara-ice-bridge-1912", "by 4.02.2027 (owner 26.12)", "Disaster that changed the law: Niagara ice bridge -> ban on the ice"),
    ("carrington-event-1859", "owner 26.12 (solar maximum 2025-26)", "the 1859 solar storm: telegraphs sparking, auroras to the Caribbean"),
    ("railroad-time-zones-1883", "owner 26.12, everyday things", "the day of two noons, 18.11.1883"),
    ("poison-squad-1906", "owner 26.12 + 28.12 (merged with patent medicines)", "patent medicines and 'tonics' -> Wiley's Poison Squad -> Pure Food and Drug Act 1906"),
    ("strange-newspaper-stories", "owner 26.12 + 28.12 (merged)", "Great Moon Hoax 1835, Cardiff Giant 1869, Kentucky meat shower 1876, airship wave 1897 (Aurora, TX)"),
    ("ice-trade", "owner 26.12, everyday things", "Frederic Tudor and the ice trade"),
    ("ellis-island-1900", "owner 26.12, what life was like", "an immigrant's day at Ellis Island c.1900"),
    ("orphan-trains", "owner 26.12, what life was like", "orphan trains 1854-1929"),
    ("year-without-summer-1816", "owner 26.12, what life was like", "Tambora and the year without a summer"),
    ("bass-reeves", "owner 26.12, real Wild West", "Deputy US Marshal Bass Reeves (no series stills)"),
    ("klondike-gold-rush", "owner 26.12, real Wild West", "Klondike 1896-99"),
    ("oklahoma-land-run-1889", "owner 26.12, real Wild West", "the land run of 22.04.1889"),
    ("zimmermann-telegram-1917", "Jan 2027 (telegram 16.01.1917; owner 22.12)", "WWI 110 years: Room 40, the offer to Mexico, US papers"),
    ("prairie-winter", "Jan 2027 (Children's Blizzard 12.01.1888; owner 22.12)", "how settler families survived the prairie winter 1870-1900"),
    ("nuremberg-1945", "Jan 2027", "Netflix 'Nuremberg': the real trials"),
    ("tesla-war-of-currents", "Jan-Feb 2027", "Tesla series ep.2: Edison vs Tesla/Westinghouse, AC vs DC"),
    ("lawrence-arab-revolt", "Feb 2027 (owner 20.12)", "Dune Part Three tie-in: Lawrence of Arabia and the Arab Revolt 1916-18"),
    ("diaz-madero-mexico", "owner 22.12, dictators series #1", "Porfirio Diaz and Francisco Madero 1910-1913"),
    ("tehlirian-trial-1921", "owner 22.12, accountability series", "Talaat Pasha's assassination and the Tehlirian acquittal 1921"),
    ("us-enters-wwi-1917", "by 6.04.2027 (110 years; owner 22.12)", "Wilson's speech, Congress vote, posters, the draft"),
    ("sultana-1865", "by 27.04.2027 (owner 22.12)", "the Sultana explosion on the Mississippi"),
    ("gilded-age", "owner 22.12", "Gilded Age New York: mansions, Jacob Riis, robber barons"),
    ("leopold-congo-morel", "owner 22.12, dictators series #2", "Leopold II, Morel, Casement, Twain (no mutilation photos)"),
    ("lemkin-genocide-word", "owner 22.12, accountability series", "Raphael Lemkin: from 1921 to the 1948 Convention"),
    ("lincoln-coffin-1901", "owner 22.12", "the 1876 body-snatching plot and the last opening of Lincoln's coffin"),
    ("paris-expo-1900", "owner 22.12", "Paris World's Fair 1900 (LOC/Commons, no Gallica scans)"),
    ("sweeney-todd-penny-dreadfuls", "owner 22.12", "Sweeney Todd and Victorian penny dreadfuls (no gore)"),
    ("mussolini-matteotti-1924", "owner 22.12, dictators series #3", "Matteotti's speech, murder and the Aventine crisis"),
    ("streicher-nuremberg", "owner 22.12, accountability series", "Streicher convicted for incitement 1946 (courtroom photos only)"),
    ("shamil-caucasus", "spring 2027 (owner 20.12)", "Dune tie-in: Imam Shamil and the Caucasian War (Herbert's Fremen source)"),
    ("solano-lopez-paraguay", "owner 22.12, dictators series #4", "Paraguayan War 1864-1870"),
    ("herero-nama-1904", "owner 22.12, accountability series", "Herero and Nama 1904-08, German recognition 2021 (no prisoner photos)"),
    ("lost-battalion-1918", "autumn 2027 (owner 22.12)", "Argonne 1918, Cher Ami"),
    ("rtlm-media-trial", "owner 22.12, accountability series", "RTLM and the ICTR media trial (short if few legal images)"),
    ("apollo-11", "any free slot", "what really happened on the Moon (NASA PD, research ready)"),
    ("magellan-1521", "when a slot frees", "Lav Diaz 'Magellan' (Dec 2026)"),
    ("tesla-wardenclyffe", "Feb 2027", "Tesla series: the tower and J.P. Morgan"),
    ("tesla-niagara-1896", "Feb 2027", "Tesla series: Niagara Falls power"),
    ("tesla-colorado-springs-1899", "Feb-Mar 2027", "Tesla series: artificial lightning"),
    ("tesla-radio-marconi", "Mar 2027", "Tesla series: who invented radio"),
    ("stauffenberg-july-1944", "reserve (owner 22.12): only if enough PD/CC BY images", "dictators series #5"),
    # owner-approved plan 28.12 (Chrome QUEUE), in owner's order; galveston + eastland already published -> dropped;
    # airship 1897 / cardiff giant / meat shower -> strange-newspaper-stories, patent medicines -> poison-squad-1906
    ("judge-parker-fort-smith", "owner 28.12 #3, real Wild West", "the hanging judge of Fort Smith (no execution photos)"),
    ("barbed-wire-fence-cutting-wars", "owner 28.12 #4, everyday things", "barbed wire and the Texas fence-cutting wars 1883-84"),
    ("general-slocum-1904", "owner 28.12 #5, disaster -> law", "General Slocum fire, steamboat inspection reform (no bodies)"),
    ("dalton-gang-coffeyville-1892", "owner 28.12 #6, real Wild West", "the Daltons' double bank raid (no bodies photo in thumbnail/cold-open)"),
    ("harvey-girls", "owner 28.12 #8, what life was like", "Fred Harvey's houses and the Harvey Girls"),
    ("cherokee-strip-1893", "owner 28.12 #11, real Wild West", "the Cherokee Outlet land run 16.09.1893"),
    ("cherry-monongah-mines", "owner 28.12 #12, disaster -> law", "Monongah 1907 + Cherry 1909 -> Bureau of Mines 1910 (no bodies)"),
    ("chisholm-trail-cowboy-life", "owner 28.12 #13, what life was like", "the Chisholm Trail and real cowboy life"),
    ("johnstown-flood-1889", "owner 28.12 #15, disaster -> law", "Johnstown flood, the South Fork club and liability law (no bodies)"),
    ("daylight-saving-1918", "owner 28.12 #16, everyday things", "the Standard Time Act 1918 and the first daylight saving"),
    ("lincoln-county-war-billy-the-kid", "owner 28.12 #17, real Wild West", "the Lincoln County War and Billy the Kid"),
    ("fox-sisters-spiritualism", "owner 28.12 #18, strange story", "the Fox sisters' rappings and the spiritualism craze"),
    ("telegraph-operator-life", "owner 28.12 #19, what life was like", "a telegraph operator's life"),
    ("mail-order-catalog", "owner 28.12 #20, everyday things", "Sears and Montgomery Ward catalogues"),
    # owner 1.01.2027: series "Inventions That Changed the World" (from the 100 Years Ago title "first phone call to London");
    # radio's invention stays in tesla-radio-marconi, this series takes broadcasting
    ("transatlantic-telephone-1927", "owner 1.01.2027, inventions #1", "the first New York-London telephone call, 7.01.1927 (radio link, AT&T + GPO)"),
    ("radio-broadcasting-1920s", "owner 1.01.2027, inventions #2", "KDKA 1920 and the radio craze of the 1920s"),
    ("bell-telephone-1876", "owner 1.01.2027, inventions #3", "Bell, Elisha Gray and the patent race; the Centennial Exhibition"),
    ("atlantic-cable-1858-1866", "owner 1.01.2027, inventions #4", "Cyrus Field, the failed 1858 cable and the Great Eastern 1866"),
    ("wright-brothers-1903", "owner 1.01.2027, inventions #5", "Kitty Hawk 1903 and the years nobody believed them"),
    ("edison-electric-light-1879", "owner 1.01.2027, inventions #6", "the light bulb race and Pearl Street 1882"),
    ("roentgen-x-rays-1895", "owner 1.01.2027, inventions #7", "X-rays: the discovery and the craze of 1896"),
    ("television-baird-1926", "owner 1.01.2027, inventions #8", "Baird's 1926 demonstration and the first television"),
    ("ford-assembly-line-1913", "owner 1.01.2027, inventions #9", "Highland Park, the moving line and the $5 day"),
    ("daguerre-photography-1839", "owner 1.01.2027, inventions #10", "the daguerreotype and the first photographs of people"),
    # owner 2.01.2027: reincarnated lamas. The Mongolian episode (bogd-khan-living-buddha) goes out of order into the free
    # slot of 9.01.2027 while the 10th Bogd's enthronement is in the news; the rest of the series strictly in order here.
    ("thirteenth-dalai-lama", "owner 2.01.2027, reincarnated lamas #2", "the 13th Dalai Lama: flight to Urga 1904, exile in India 1910, Tibet's 1913 proclamation"),
    ("dalai-lama-search-1933", "owner 2.01.2027, reincarnated lamas #3", "the Lhamo Latso vision, Taktser, Ma Bufang and the enthronement of 22.02.1940"),
    ("golden-urn-panchen-lama", "owner 2.01.2027, reincarnated lamas #4", "the Qing Golden Urn of 1793 and the Panchen Lamas"),
]


def need(scene: dict) -> tuple[int, int]:
    words = len(scene.get("narration", "").split())
    secs = words / 130 * 60
    want = max(1, round(secs / 6.5)) if words else 0
    have = len(scene.get("images") or []) + len(scene.get("cards") or []) + len(scene.get("maps") or []) \
        + (1 if scene.get("quote") else 0)
    return have, want


def state(p: Path) -> str:
    b = p / "build"
    if (b / "youtube_id.txt").exists():
        return "uploaded"
    if (b / f"{p.name}.mp4").exists():
        return "rendered"
    if (p / "audio").exists() and any((p / "audio").glob("*")):
        return "voiced"
    return "script"


def main() -> None:
    rows = []
    for p in sorted(EP.iterdir()):
        y = p / "episode.yaml"
        if not y.exists() or p.name in SKIP:
            continue
        e = yaml.safe_load(y.read_text())
        st = state(p)
        if st == "uploaded":
            continue
        gaps, total = [], 0
        for s in e.get("scenes", []):
            have, want = need(s)
            if want - have > 0:
                gaps.append((want - have, s["id"]))
                total += want - have
        gaps.sort(reverse=True)
        slot = (p / "build" / "want_slot.txt")
        rows.append({"ep": p.name, "title": e.get("title", ""), "state": st, "short": total,
                     "gaps": gaps, "slot": slot.read_text().strip()[:10] if slot.exists() else "",
                     "series": e.get("series", "")})

    def key(r):
        pr = PRIORITY.index(r["ep"]) if r["ep"] in PRIORITY else len(PRIORITY)
        return (pr, r["short"])
    rows.sort(key=key)

    out = ["# Archive Tales — PIPELINE (порядок работы)", "",
           "Генерируется `status.py` — не править вручную. Порядок задаётся списком PRIORITY в status.py.",
           "Правило (владелец 16.12.2026): **сначала доделываем начатые выпуски сверху вниз, новые темы — только когда",
           "у начатых нет пробелов или они ждут только Chrome.** Chrome берёт запросы в этом же порядке.", "",
           "| # | Выпуск | Состояние | Слот | Не хватает фото (оценка) | Главные пробелы |",
           "|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        g = ", ".join(f"{sid} +{n}" for n, sid in r["gaps"][:6])
        out.append(f"| {i} | `{r['ep']}` {r['title'][:55]} | {r['state']} | {r['slot']} | {r['short']} | {g} |")
    out += ["", "## Новые темы (по решению владельца) — начинать, когда начатые выше ждут только Chrome", "",
            "| Тема | Когда | Зачем |", "|---|---|---|"]
    out += [f"| `{a}` | {b} | {c} |" for a, b, c in PLANNED]
    text = "\n".join(out) + "\n"
    (ROOT / "PIPELINE.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
