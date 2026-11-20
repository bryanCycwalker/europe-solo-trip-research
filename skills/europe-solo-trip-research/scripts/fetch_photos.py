"""Find and download freely licensed card photos from Wikimedia Commons, with credits.

Usage:
    python fetch_photos.py photos.json out_dir

photos.json: [{"id": "A", "search": "Geirangerfjord", "pick": 0}, ...]
    search  Commons search text (File namespace). Featured/quality pictures are tried first.
    pick    which acceptable result to take (0 = first); change it after looking at the image.
    file    optional exact "File:…" title, skips the search.

Writes <id>.jpg (max 1400 px wide, JPEG q=72) and credits.json:
    {"A": {"title", "artist", "license", "page"}}
Only CC0 / public domain / CC BY / CC BY-SA files are accepted; the page must show the credit.
Only the search text is sent to Wikimedia; the User-Agent is generic.
"""
import io, json, re, sys, time
# Windows consoles (cp950 etc.) cannot print every place name; never crash on a print
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(errors="backslashreplace")
    except Exception: pass
from pathlib import Path

import requests
from PIL import Image

API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "europe-solo-trip-research-skill/1.0 (+https://europesolo.com; card photos)"}
OK = re.compile(r"^(CC0|Public domain|PD|CC BY(-SA)? [\d.]+)", re.I)


def api(params):
    for i in range(4):  # Commons sometimes answers an empty/HTML page when rate limited
        r = requests.get(API, params=params, headers=UA, timeout=30)
        try:
            return r.json()
        except ValueError:
            time.sleep(3 * (i + 1))
    raise SystemExit("Wikimedia Commons API did not answer; try again later")


def strip(html):
    return re.sub(r"<[^>]+>", "", html or "").strip()


def candidates(search):
    for q in (f"{search} incategory:Featured_pictures_on_Wikimedia_Commons",
              f"{search} incategory:Quality_images", search):
        r = api({"action": "query", "format": "json", "generator": "search",
                 "gsrsearch": f"filetype:bitmap {q}", "gsrnamespace": 6, "gsrlimit": 15,
                 "prop": "imageinfo", "iiprop": "url|extmetadata|size", "iiurlwidth": 1400})
        pages = sorted(r.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
        for p in pages:
            ii = p["imageinfo"][0]
            md = ii.get("extmetadata", {})
            lic = strip(md.get("LicenseShortName", {}).get("value"))
            if ii.get("width", 0) < 1200 or not (1.2 <= ii["width"] / ii["height"] <= 2.0) or not OK.match(lic):
                continue  # want landscape, big enough, free licence
            yield {"title": p["title"], "thumb": ii["thumburl"], "page": ii["descriptionurl"],
                   "artist": strip(md.get("Artist", {}).get("value"))[:80] or "Unknown", "license": lic}


def by_title(title):
    r = api({"action": "query", "format": "json", "titles": title, "prop": "imageinfo",
             "iiprop": "url|extmetadata", "iiurlwidth": 1400})
    p = next(iter(r["query"]["pages"].values()))
    ii = p["imageinfo"][0]; md = ii.get("extmetadata", {})
    return {"title": p["title"], "thumb": ii["thumburl"], "page": ii["descriptionurl"],
            "artist": strip(md.get("Artist", {}).get("value"))[:80] or "Unknown",
            "license": strip(md.get("LicenseShortName", {}).get("value"))}


def main(src, out_dir):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    cf = out / "credits.json"
    credits = json.load(open(cf, encoding="utf-8")) if cf.exists() else {}
    for job in json.load(open(src, encoding="utf-8")):
        if job["id"] in credits and (out / f'{job["id"]}.jpg').exists() and not job.get("redo"):
            continue  # already fetched; set "redo": true to replace
        c = by_title(job["file"]) if job.get("file") else None
        if not c:
            found = list(candidates(job["search"]))
            if not found:
                print("no free landscape photo for", job["search"]); continue
            c = found[min(job.get("pick", 0), len(found) - 1)]
        img = Image.open(io.BytesIO(requests.get(c["thumb"], headers=UA, timeout=60).content)).convert("RGB")
        img.thumbnail((1400, 1400))
        img.save(out / f'{job["id"]}.jpg', "JPEG", quality=72, optimize=True, progressive=True)
        credits[job["id"]] = {k: c[k] for k in ("title", "artist", "license", "page")}
        json.dump(credits, open(cf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        time.sleep(1)
        print(job["id"], c["title"], c["license"], (out / f'{job["id"]}.jpg').stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
