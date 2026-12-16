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
    "troy-schliemann", "eastland-1915", "britannic-1916", "jack-the-ripper",
    "azorian", "peshtigo-1871", "lindbergh-1927",
]
SKIP = {"1918-flu"}          # kept only for comparison (auto vs hand-picked)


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
    text = "\n".join(out) + "\n"
    (ROOT / "PIPELINE.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
