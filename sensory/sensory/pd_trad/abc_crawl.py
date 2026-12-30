"""Polite crawl of abcnotation.com for lullabies (owner 30.12.2026: lullabies of the world). 5 s between requests (the site is slow, ~30 s per search).
Saves abc_catalog/catalog.json: [{url, T, C, O, R, S, B, Z, F, abc}]. Selection (PD check) is done by hand afterwards.
    python3 abc_crawl.py
"""
import html, json, re, time, urllib.parse, urllib.request
from pathlib import Path
OUT = Path(__file__).resolve().parent / "abc_catalog" / "catalog.json"
UA = {"User-Agent": "HappyBearKids-research/1.0"}
QUERIES = ["lullaby", "cradle song", "berceuse", "wiegenlied", "nana", "ninna nanna", "vaggvisa", "bysan", "kolysanka",
           "kolyskova", "komoriuta", "arrorro", "duermete", "nanita", "suo gan", "hushaby", "hush a bye", "baloo",
           "seoithin", "lulla", "schlummer", "sleep song", "cradle", "dandling"]
PAGES = 4


def get(url):
    import subprocess
    time.sleep(5)
    r = subprocess.run(["curl", "-s", "-m", "150", "-A", UA["User-Agent"], url], capture_output=True)
    if r.returncode:
        print("ERR", r.returncode, url[:90]); return ""
    return r.stdout.decode("utf-8", "ignore")


seen, cat = set(), json.loads(OUT.read_text()) if OUT.exists() else []
done = {c["url"] for c in cat}
for q in QUERIES:
    for p in range(PAGES):
        s = get(f"https://abcnotation.com/searchTunes?q={urllib.parse.quote(q)}&f=c&o=a&s={p * 10}")
        links = list(dict.fromkeys(re.findall(r'href="(/tunePage\?a=[^"]+)"', s)))
        if not links:
            break
        for l in links:
            u = "https://abcnotation.com" + html.unescape(l)
            if u in seen or u in done:
                continue
            seen.add(u)
            t = get(u)
            m = re.search(r"<textarea[^>]*>(.*?)</textarea>", t, re.S)
            if not m:
                continue
            abc = html.unescape(m.group(1))
            f = {k: " / ".join(re.findall(rf"^{k}:(.*)$", abc, re.M)).strip() for k in "TCORSBZFN"}
            cat.append({"url": u, "q": q, **f, "abc": abc})
            print(len(cat), q, "|", f["T"][:50], "|", f["O"][:25], "|", f["C"][:25])
        OUT.write_text(json.dumps(cat, ensure_ascii=False, indent=1))
print("done", len(cat))
