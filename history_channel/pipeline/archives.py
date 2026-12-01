"""Search public archives and keep only images that are safe to use on a monetized channel.

Sources:
  commons     - Wikimedia Commons (huge, mirrors LoC/NARA/CDC/Wellcome items, good license metadata)
  smithsonian - Smithsonian Open Access (CC0 only). Key: SI_API_KEY (free at api.data.gov; DEMO_KEY is rate-limited)
  europeana   - Europeana, aggregated European archives. Key: EUROPEANA_KEY (free; "api2demo" for testing)
  wellcome    - Wellcome Collection (history of medicine)
  met         - The Metropolitan Museum of Art (public-domain objects, CC0): paintings, engravings, prints
  aic         - Art Institute of Chicago (public-domain works, CC0)
  cleveland   - Cleveland Museum of Art (CC0)
  loc         - Library of Congress (photos & prints); sometimes answers scripts with a Cloudflare check

Every candidate carries: source, id, title, page_url, download_url, license, credit, width, height.
Only licenses in ALLOWED are returned. NC (non-commercial) and ND (no-derivatives) are always rejected,
because a monetized YouTube video is commercial use and Ken Burns motion/cropping is a derivative.
"""
from __future__ import annotations

import html
import os
import re
import time

import requests

UA = "ArchiveTalesPipeline/0.2 (educational history channel; https://github.com/mikagit25/forkids) python-requests"
SESSION = requests.Session()
SESSION.headers["User-Agent"] = UA
MIN_WIDTH = 900


def _get(url, params=None, retries=5, timeout=30):
    for attempt in range(retries):
        try:
            r = SESSION.get(url, params=params, timeout=timeout)
            if r.status_code == 429:
                time.sleep(8 * (attempt + 1))
                continue
            r.raise_for_status()
            return r
        except requests.RequestException:
            if attempt == retries - 1:
                raise
            time.sleep(2 * (attempt + 1))
    return None  # all retries exhausted (rate-limited)


def _strip_html(s: str | None) -> str:
    if not s:
        return ""
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


# ---------------------------------------------------------------- license rules
# ShareAlike (CC BY-SA) arguably forces the whole video to be released under BY-SA.
# Off by default for a monetized channel; flip to True if you accept that.
ALLOW_SHARE_ALIKE = False


def license_ok(lic: str) -> bool:
    l = lic.lower().replace("_", "-")
    tokens = re.split(r"[-\s/,.]", l)
    if "nc" in tokens or "nd" in tokens:
        return False
    if "sa" in tokens and not ALLOW_SHARE_ALIKE:
        return False
    if "non-commercial" in l or "noncommercial" in l or "no derivatives" in l:
        return False
    good = ("public domain", "pd", "pdm", "cc0", "cc-0", "cc by", "cc-by", "no known restrictions",
            "no known copyright", "us government", "pd-usgov",
            "no restrictions",          # Commons {{No restrictions}} = Flickr Commons "no known copyright restrictions"
            "copyrighted free use")     # Commons {{Copyrighted free use}}: any use, no conditions
    return any(l.startswith(g) or g in l for g in good) or l.strip() == "attribution"   # {{Attribution}}: credit only


# ---------------------------------------------------------------- Wikimedia Commons
def search_commons(query: str, limit: int = 30) -> list[dict]:
    params = {
        "action": "query", "format": "json", "formatversion": "2",
        "generator": "search", "gsrsearch": f"{query} filetype:bitmap", "gsrnamespace": "6",
        "gsrlimit": str(limit),  # noqa
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": "3000",
    }
    data = {}
    for attempt in range(5):   # Commons answers 200 + {"error": "cirrussearch-too-busy-error"} under load
        data = _get("https://commons.wikimedia.org/w/api.php", params).json()
        if "error" not in data:
            break
        time.sleep(2 + 3 * attempt)
    else:
        raise RuntimeError(f"Commons search failed: {data.get('error', {}).get('code')}")
    time.sleep(0.5)            # be polite: one search at a time
    pages = sorted(data.get("query", {}).get("pages", []), key=lambda p: p.get("index", 999))
    out = []
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        if ii.get("mime") not in ("image/jpeg", "image/png", "image/tiff"):
            continue
        md = ii.get("extmetadata", {})
        lic = _strip_html(md.get("LicenseShortName", {}).get("value")) or _strip_html(md.get("License", {}).get("value"))
        if not lic or not license_ok(lic):
            continue
        if ii.get("width", 0) < MIN_WIDTH:
            continue
        artist = _strip_html(md.get("Artist", {}).get("value"))
        credit = _strip_html(md.get("Credit", {}).get("value"))
        date = _strip_html(md.get("DateTimeOriginal", {}).get("value"))
        title = p["title"].removeprefix("File:").rsplit(".", 1)[0]
        out.append({
            "source": "commons",
            "id": f"commons:{p['pageid']}",
            "title": title,
            "description": _strip_html(md.get("ImageDescription", {}).get("value"))[:400],
            "date": date,
            "page_url": ii.get("descriptionurl"),
            # thumburl is a server-side resize to <=3000px wide, avoids 100MB TIFF originals
            "download_url": ii.get("thumburl") or ii.get("url"),
            "license": lic,
            "credit": ", ".join(x for x in (artist, credit) if x)[:200] or "Wikimedia Commons",
            "width": ii.get("width"), "height": ii.get("height"),
        })
    return out


def _commons_record(p: dict) -> dict | None:
    ii = (p.get("imageinfo") or [{}])[0]
    if not ii:
        return None
    md = ii.get("extmetadata", {})
    lic = _strip_html(md.get("LicenseShortName", {}).get("value")) or _strip_html(md.get("License", {}).get("value"))
    if not lic or not license_ok(lic):
        return None
    artist = _strip_html(md.get("Artist", {}).get("value"))
    credit = _strip_html(md.get("Credit", {}).get("value"))
    return {
        "source": "commons", "id": f"commons:{p['pageid']}",
        "title": p["title"].removeprefix("File:").rsplit(".", 1)[0],
        "description": _strip_html(md.get("ImageDescription", {}).get("value"))[:400],
        "date": _strip_html(md.get("DateTimeOriginal", {}).get("value")),
        "page_url": ii.get("descriptionurl"), "download_url": ii.get("thumburl") or ii.get("url"),
        "license": lic, "credit": ", ".join(x for x in (artist, credit) if x)[:200] or "Wikimedia Commons",
        "width": ii.get("width"), "height": ii.get("height"),
        "download_fallbacks": _commons_thumb_fallback(ii),
    }


def commons_files(pageids: list[str]) -> list[dict]:
    """Many Commons files in batches of 50 page ids per request (one request per file gets rate-limited, 429)."""
    out = []
    for i in range(0, len(pageids), 50):
        params = {"action": "query", "format": "json", "formatversion": "2", "pageids": "|".join(pageids[i:i + 50]),
                  "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": "3000"}
        for attempt in range(6):
            r = _get("https://commons.wikimedia.org/w/api.php", params)
            data = r.json() if r is not None else {"error": "429"}
            if "error" not in data:
                break
            time.sleep(15 * (attempt + 1))
        for p in data.get("query", {}).get("pages", []):
            c = _commons_record(p)
            if c:
                out.append(c)
        time.sleep(1.0)
    return out


def commons_file(title: str) -> dict | None:
    """One specific Commons file, picked by hand (e.g. "File:Foo.jpg"). Licence is still checked."""
    params = {"action": "query", "format": "json", "formatversion": "2",
              "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": "3000"}
    if title.startswith("curid:"):            # page id, e.g. "curid:25513204" (short and unambiguous)
        params["pageids"] = title.split(":", 1)[1]
    else:
        title = title if title.startswith("File:") else "File:" + title
        params["titles"] = title
    data = {}
    for attempt in range(5):
        resp = _get("https://commons.wikimedia.org/w/api.php", params)
        if resp is None:
            time.sleep(10 * (attempt + 1))
            continue
        data = resp.json()
        if "error" not in data:
            break
        time.sleep(2 + 3 * attempt)
    pages = data.get("query", {}).get("pages", [])
    if not pages or "imageinfo" not in pages[0]:
        print(f"   ! not found on Commons: {title}")
        return None
    p = pages[0]
    ii = p["imageinfo"][0]
    md = ii.get("extmetadata", {})
    lic = _strip_html(md.get("LicenseShortName", {}).get("value")) or _strip_html(md.get("License", {}).get("value"))
    if not lic or not license_ok(lic):
        print(f"   ! licence not allowed ({lic}): {title}")
        return None
    artist = _strip_html(md.get("Artist", {}).get("value"))
    credit = _strip_html(md.get("Credit", {}).get("value"))
    return {
        "source": "commons", "id": f"commons:{p['pageid']}",
        "title": p["title"].removeprefix("File:").rsplit(".", 1)[0],
        "description": _strip_html(md.get("ImageDescription", {}).get("value"))[:400],
        "date": _strip_html(md.get("DateTimeOriginal", {}).get("value")),
        "page_url": ii.get("descriptionurl"), "download_url": ii.get("thumburl") or ii.get("url"),
        "license": lic, "credit": ", ".join(x for x in (artist, credit) if x)[:200] or "Wikimedia Commons",
        "width": ii.get("width"), "height": ii.get("height"),
        "download_fallbacks": _commons_thumb_fallback(ii),
    }


# ---------------------------------------------------------------- Library of Congress
def _loc_rights(item: dict) -> str:
    texts = []
    for k in ("rights_advisory", "rights", "rights_information"):
        v = item.get(k)
        if isinstance(v, list):
            texts += [str(x) for x in v]
        elif v:
            texts.append(str(v))
    return " ".join(texts)


def _loc_best_image(data: dict) -> tuple[str | None, int, int]:
    best = (None, 0, 0)
    for res in data.get("resources", []) or []:
        files = res.get("files") or []
        for group in files:
            for f in (group if isinstance(group, list) else [group]):
                if f.get("mimetype") == "image/jpeg" and f.get("width"):
                    if f["width"] > best[1] and f["width"] <= 4000:
                        best = (f.get("url"), f["width"], f.get("height") or 0)
        if best[0]:
            break
    if not best[0]:
        urls = data.get("item", {}).get("image_url") or data.get("image_url") or []
        if urls:
            u = urls[-1].split("#")[0]
            best = (("https:" + u) if u.startswith("//") else u, 0, 0)
    return best


def search_loc_mirror(query: str, limit: int = 20) -> list[dict]:
    """Library of Congress photos via their Wikimedia Commons copies (bulk-uploaded with LCCN / loc.gov links).
    Used because the loc.gov search API sits behind a Cloudflare bot check for servers; we never try to get past
    such checks. The image files themselves (tile.loc.gov) stay reachable."""
    out = []
    for it in search_commons(f'{query} insource:"loc.gov"', limit):
        m = re.search(r"LCCN\s?(\d{8,12})", it["title"]) or re.search(r"loc\.gov/(?:pictures/)?item/(\d{8,12})",
                                                                     it.get("description", ""))
        it["credit"] = "Library of Congress" + (f", LCCN {m.group(1)}" if m else "") + " (via Wikimedia Commons)"
        it["archive"] = "loc"
        it["lccn"] = m.group(1) if m else None
        out.append(it)
    best = {}                        # Commons often holds 2-3 scans of one LoC item: keep the largest
    for it in out:
        k = it["lccn"] or it["id"]
        if k not in best or (it.get("width") or 0) > (best[k].get("width") or 0):
            best[k] = it
    return [it for it in out if best.get(it["lccn"] or it["id"]) is it]


def search_loc(query: str, limit: int = 15) -> list[dict]:
    try:
        resp = _get("https://www.loc.gov/photos/", {"q": query, "fo": "json", "c": str(limit)}, retries=1)
    except Exception as e:
        if "403" in str(e):          # Cloudflare bot check -> use the Commons mirror of LoC photos
            return search_loc_mirror(query)
        raise
    data = resp.json()
    out = []
    for r in data.get("results", []):
        item_url = r.get("url") or r.get("id")
        if not item_url or not r.get("image_url"):
            continue
        if r.get("access_restricted"):
            continue
        time.sleep(0.7)  # LoC asks for gentle crawling
        try:
            d = _get(item_url.rstrip("/") + "/", {"fo": "json"}).json()
        except Exception:
            continue
        item = d.get("item", {})
        rights = _loc_rights(item)
        if not rights or not license_ok(rights):
            continue
        url, w, h = _loc_best_image(d)
        if not url or (w and w < MIN_WIDTH):
            continue
        call = item.get("call_number") or item.get("reproduction_number") or ""
        if isinstance(call, list):
            call = call[0] if call else ""
        out.append({
            "source": "loc",
            "id": "loc:" + item_url.rstrip("/").rsplit("/", 1)[-1],
            "title": r.get("title", "")[:200],
            "description": " ".join(item.get("summary") or [])[:400] if isinstance(item.get("summary"), list) else "",
            "date": r.get("date", ""),
            "page_url": item_url,
            "download_url": url,
            "license": "No known restrictions on publication (Library of Congress)",
            "credit": f"Library of Congress{', ' + call if call else ''}",
            "width": w, "height": h,
        })
    return out


# ---------------------------------------------------------------- Wellcome Collection
def search_wellcome(query: str, limit: int = 20) -> list[dict]:
    data = _get("https://api.wellcomecollection.org/catalogue/v2/images",
                {"query": query, "pageSize": str(limit)}).json()
    out = []
    for r in data.get("results", []):
        loc = (r.get("locations") or [{}])[0]
        lic = loc.get("license") or {}
        lic_id = lic.get("id", "")
        if lic_id not in ("pdm", "cc-0", "cc-by"):
            continue
        info = loc.get("url", "")
        if not info.endswith("info.json"):
            continue
        src = r.get("source") or {}
        out.append({
            "source": "wellcome",
            "id": f"wellcome:{r['id']}",
            "title": src.get("title", "")[:200],
            "description": "",
            "date": "",
            "page_url": f"https://wellcomecollection.org/works/{src.get('id')}" if src.get("id") else "https://wellcomecollection.org",
            "download_url": info.replace("info.json", "full/max/0/default.jpg"),
            "download_fallbacks": [info.replace("info.json", s) for s in
                                   ("full/full/0/default.jpg", "full/2048,/0/default.jpg", "full/1338,/0/default.jpg")],
            "license": lic.get("label") or lic_id,
            "credit": "Wellcome Collection" + (" (CC BY 4.0)" if lic_id == "cc-by" else ""),
            "width": 0, "height": 0,
        })
    return out


# ---------------------------------------------------------------- Smithsonian Open Access (CC0)
def search_smithsonian(query: str, limit: int = 20) -> list[dict]:
    key = os.environ.get("SI_API_KEY", "DEMO_KEY")
    data = _get("https://api.si.edu/openaccess/api/v1.0/search",
                {"q": f"{query} AND online_media_type:Images", "rows": str(limit), "api_key": key}).json()
    out = []
    for row in data.get("response", {}).get("rows", []):
        dn = row.get("content", {}).get("descriptiveNonRepeating", {})
        for m in (dn.get("online_media") or {}).get("media", [])[:1]:
            if m.get("type") != "Images" or (m.get("usage") or {}).get("access") != "CC0":
                continue
            content = m.get("content") or ""
            if "deliveryService" not in content:
                continue
            dates = (row.get("content", {}).get("indexedStructured", {}) or {}).get("date") or []
            out.append({
                "source": "smithsonian",
                "id": f"smithsonian:{m.get('idsId') or content.split('id=')[-1]}",
                "title": (row.get("title") or "")[:200],
                "description": "",
                "date": " ".join(dates) if isinstance(dates, list) else str(dates),
                "page_url": dn.get("record_link") or dn.get("guid") or "https://www.si.edu/openaccess",
                "download_url": content + "&max=3000",
                "license": "CC0",
                "credit": f"Smithsonian ({row.get('unitCode', '')})",
                "width": 0, "height": 0,
            })
    return out


# ---------------------------------------------------------------- Europeana
EUROPEANA_OK = ("publicdomain/mark", "publicdomain/zero", "licenses/by/")


def search_europeana(query: str, limit: int = 20) -> list[dict]:
    key = os.environ.get("EUROPEANA_KEY", "api2demo")
    data = _get("https://api.europeana.eu/record/v2/search.json",
                {"wskey": key, "query": query, "qf": "TYPE:IMAGE", "reusability": "open",
                 "media": "true", "rows": str(limit), "profile": "standard"}).json()
    out = []
    for it in data.get("items", []):
        rights = (it.get("rights") or [""])[0]
        if not any(r in rights for r in EUROPEANA_OK):
            continue
        by = (it.get("edmIsShownBy") or [None])[0]
        if not by:
            continue
        # IIIF previews are often sized down ("/full/512,/"); ask for a large version instead
        by = re.sub(r"/full/\d*,\d*/", "/full/max/", by)
        lic = ("Public domain" if "publicdomain/mark" in rights else
               "CC0" if "publicdomain/zero" in rights else "CC BY " + (re.findall(r"by/([\d.]+)", rights) or [""])[0])
        page = (it.get("guid") or "").split("?")[0]
        out.append({
            "source": "europeana",
            "id": f"europeana:{it.get('id', '').strip('/')}",
            "title": ((it.get("title") or [""])[0])[:200],
            "description": " ".join((it.get("dcDescription") or [])[:1])[:400],
            "date": " ".join(str(y) for y in (it.get("year") or [])),
            "page_url": page,
            "download_url": by,
            "license": lic,
            "credit": f"{(it.get('dataProvider') or ['Europeana'])[0]} via Europeana",
            "width": 0, "height": 0,
        })
    return out


# ---------------------------------------------------------------- Museums: paintings, engravings, prints (all PD/CC0)
def search_met(query: str, limit: int = 12) -> list[dict]:
    """The Metropolitan Museum of Art Open Access (public-domain objects are CC0)."""
    ids = _get("https://collectionapi.metmuseum.org/public/collection/v1.1/search",
               {"q": query, "hasImages": "true", "limit": str(limit * 2)}).json().get("objectIDs") or []
    out = []
    for oid in ids[: limit * 2]:
        try:
            o = _get(f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{oid}").json()
        except Exception:
            continue
        if not o.get("isPublicDomain") or not o.get("primaryImage"):
            continue
        out.append({
            "source": "met", "id": f"met:{oid}", "title": (o.get("title") or "")[:200],
            "description": " ".join(x for x in (o.get("artistDisplayName"), o.get("medium")) if x)[:300],
            "date": o.get("objectDate") or "", "page_url": o.get("objectURL"),
            "download_url": o["primaryImage"], "license": "CC0 (Metropolitan Museum of Art)",
            "credit": "The Metropolitan Museum of Art", "width": 0, "height": 0,
        })
        if len(out) >= limit:
            break
    return out


def search_aic(query: str, limit: int = 12) -> list[dict]:
    """Art Institute of Chicago (public-domain works are CC0)."""
    data = _get("https://api.artic.edu/api/v1/artworks/search",
                {"q": query, "limit": "40", "fields": "id,title,date_display,image_id,is_public_domain,artist_title"}).json()
    out = []
    for a in data.get("data", []):
        if not a.get("is_public_domain") or not a.get("image_id"):
            continue
        out.append({
            "source": "aic", "id": f"aic:{a['id']}", "title": (a.get("title") or "")[:200],
            "description": a.get("artist_title") or "", "date": a.get("date_display") or "",
            "page_url": f"https://www.artic.edu/artworks/{a['id']}",
            "download_url": f"https://www.artic.edu/iiif/2/{a['image_id']}/full/1686,/0/default.jpg",
            "license": "CC0 (Art Institute of Chicago)", "credit": "Art Institute of Chicago", "width": 0, "height": 0,
        })
        if len(out) >= limit:
            break
    return out


def search_cleveland(query: str, limit: int = 12) -> list[dict]:
    """Cleveland Museum of Art Open Access (CC0)."""
    data = _get("https://openaccess-api.clevelandart.org/api/artworks/",
                {"q": query, "cc0": "1", "has_image": "1", "limit": str(limit)}).json()
    out = []
    for c in data.get("data", []):
        img = (c.get("images") or {}).get("print") or (c.get("images") or {}).get("web") or {}
        if not img.get("url"):
            continue
        out.append({
            "source": "cleveland", "id": f"cleveland:{c['id']}", "title": (c.get("title") or "")[:200],
            "description": (c.get("tombstone") or "")[:300], "date": c.get("creation_date") or "",
            "page_url": c.get("url"), "download_url": img["url"], "license": "CC0 (Cleveland Museum of Art)",
            "credit": "Cleveland Museum of Art", "width": int(img.get("width") or 0), "height": int(img.get("height") or 0),
        })
        if len(out) >= limit:
            break
    return out


# ---------------------------------------------------------------- DPLA (Digital Public Library of America)
def _dpla_provider(doc: dict) -> str:
    p = doc.get("dataProvider") or "DPLA"
    if isinstance(p, list):
        p = p[0] if p else "DPLA"
    return p.get("name", "DPLA") if isinstance(p, dict) else str(p)


def search_dpla(query: str, limit: int = 20) -> list[dict]:
    key = os.environ.get("DPLA_API_KEY", "")
    if not key:
        return []
    data = _get("https://api.dp.la/v2/items",
                {"q": query, "api_key": key, "page_size": str(limit),
                 "sourceResource.type": "image", "rightsCategory": "Unlimited Re-Use"}).json()
    out = []
    for doc in data.get("docs", []):
        src = doc.get("sourceResource", {})
        # the licence is a rightsstatements.org / creativecommons URI in the top-level `rights`
        uri = doc.get("rights") if isinstance(doc.get("rights"), str) else ""
        rights = uri or " ".join(src.get("rights") or [])
        ok_uri = re.search(r"rightsstatements\.org/vocab/(NoC-US|NKC)|creativecommons\.org/(publicdomain|licenses/by/)",
                           uri or "")
        if not ok_uri and not license_ok(rights) and "no known copyright" not in rights.lower() \
                and "public domain" not in rights.lower():
            continue
        url = doc.get("object") or ""
        if not url or not url.startswith("http"):
            continue
        # `object` is a thumbnail; CONTENTdm sites serve the full image through IIIF
        m = re.match(r"(https?://[^/]+)/utils/getthumbnail/collection/([^/]+)/id/(\d+)", url)
        if m:
            url = f"{m.group(1)}/digital/iiif/{m.group(2)}/{m.group(3)}/full/full/0/default.jpg"
        if ok_uri:
            rights = {"NoC-US": "No Copyright - United States", "NKC": "No known copyright"}.get(
                (re.search(r"vocab/([A-Za-z-]+)/", uri) or [None, ""])[1], uri)
        dates = src.get("date") or [{}]
        date_str = dates[0].get("displayDate", "") if isinstance(dates[0], dict) else str(dates[0])
        out.append({
            "source": "dpla",
            "id": f"dpla:{doc.get('id', '')}",
            "title": (src.get("title") or [""])[0][:200] if isinstance(src.get("title"), list) else str(src.get("title", ""))[:200],
            "description": "",
            "date": date_str,
            "page_url": doc.get("isShownAt") or "https://dp.la",
            "download_url": url,
            "license": rights[:100] or "Public domain",
            "credit": f"{_dpla_provider(doc)} via DPLA",
            "width": 0, "height": 0,
        })
    return out


def museum_object(ref: str) -> dict | None:
    """A specific hand-picked object: 'met:437803', 'aic:12345', 'cleveland:2025.10' style refs."""
    src, oid = ref.split(":", 1)
    try:
        if src == "met":
            o = _get(f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{oid}").json()
            if not o.get("isPublicDomain"):
                return None
            return {"source": "met", "id": ref, "title": o.get("title", ""), "description": "", "date": o.get("objectDate", ""),
                    "page_url": o.get("objectURL"), "download_url": o.get("primaryImage"),
                    "license": "CC0 (Metropolitan Museum of Art)", "credit": "The Metropolitan Museum of Art", "width": 0, "height": 0}
        if src == "aic":
            a = _get(f"https://api.artic.edu/api/v1/artworks/{oid}",
                     {"fields": "id,title,date_display,image_id,is_public_domain"}).json()["data"]
            if not a.get("is_public_domain"):
                return None
            return {"source": "aic", "id": ref, "title": a.get("title", ""), "description": "", "date": a.get("date_display", ""),
                    "page_url": f"https://www.artic.edu/artworks/{oid}",
                    "download_url": f"https://www.artic.edu/iiif/2/{a['image_id']}/full/1686,/0/default.jpg",
                    "license": "CC0 (Art Institute of Chicago)", "credit": "Art Institute of Chicago", "width": 0, "height": 0}
        if src == "cleveland":
            c = _get(f"https://openaccess-api.clevelandart.org/api/artworks/{oid}").json()["data"]
            if c.get("share_license_status") != "CC0":
                return None
            img = c["images"].get("print") or c["images"]["web"]
            return {"source": "cleveland", "id": ref, "title": c.get("title", ""), "description": "", "date": c.get("creation_date", ""),
                    "page_url": c.get("url"), "download_url": img["url"], "license": "CC0 (Cleveland Museum of Art)",
                    "credit": "Cleveland Museum of Art", "width": 0, "height": 0}
    except Exception as e:
        print(f"   ! {ref}: {e}")
    return None


SOURCES = {"commons": search_commons, "met": search_met, "aic": search_aic, "cleveland": search_cleveland,
           "smithsonian": search_smithsonian, "europeana": search_europeana,
           "wellcome": search_wellcome, "loc": search_loc, "dpla": search_dpla}
DEFAULT_SOURCES = ("commons", "smithsonian", "europeana", "wellcome", "met", "aic", "cleveland", "loc", "dpla")


DISABLED: set[str] = set()
FAILS: dict[str, int] = {}


def search_all(query: str, sources=DEFAULT_SOURCES) -> list[dict]:
    """Interleave results so one archive does not dominate the scene.

    Commons goes first: it has the best license metadata and mirrors most LoC/NARA/CDC photos.
    loc.gov sometimes answers scripts with a Cloudflare bot check; then it is skipped for the run.
    """
    lists = []
    for s in sources:
        if s in DISABLED:
            continue
        try:
            lists.append(SOURCES[s](query))
        except Exception as e:  # one archive being down must not stop the episode
            FAILS[s] = FAILS.get(s, 0) + 1
            if FAILS[s] >= 3:
                print(f"   ! {s} unavailable ({str(e)[:80]}), skipping it for the rest of this run")
                DISABLED.add(s)
            else:
                print(f"   ! {s} search failed for '{query}' ({str(e)[:60]})")
            lists.append([])
    out = []
    for i in range(max((len(l) for l in lists), default=0)):
        for l in lists:
            if i < len(l):
                out.append(l[i])
    return out


def _commons_thumb_fallback(ii: dict) -> list[str]:
    """Some Commons originals are truncated JPEGs; a re-encoded 1920px server thumbnail of them is intact."""
    url = (ii.get("url") or "").split("?")[0]
    m = re.match(r"https://upload\.wikimedia\.org/wikipedia/commons/(\w/\w\w)/(.+)$", url)
    if not m or (ii.get("width") or 0) <= 1920 or url.lower().endswith((".tif", ".tiff", ".pdf", ".djvu")):
        return []
    return [f"https://upload.wikimedia.org/wikipedia/commons/thumb/{m[1]}/{m[2]}/1920px-{m[2]}"]
