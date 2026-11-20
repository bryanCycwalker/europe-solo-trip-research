"""Self-contained web page of every place in the plan, ready to publish as a (private) Artifact.

Artifact pages can't load map tiles (only whitelisted script CDNs are allowed), so this page
draws its own basemap: Natural Earth 1:10m countries, clipped and simplified into inline SVG.
Points come from OpenStreetMap (Nominatim), sharing route_map.py's cache.

Usage:
    python places_page.py places.json out.html

places.json is the same file places_map.py uses; optional extra keys:
    "name": page title (short name, e.g. "北歐波羅的海地點圖"),
    "subtitle": one line (e.g. "2027 夏季 30 晚｜示意日期 7/14–8/15")
Each place may also have "note" (one short line shown in the card).
"""
import json, math, sys
# Windows consoles (cp950 etc.) cannot print every place name; never crash on a print
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(errors="backslashreplace")
    except Exception: pass
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from route_map import geocode, natural_earth, CACHE  # noqa: E402
from places_map import gmaps  # noqa: E402

TYPE_TOKENS = ["--t1", "--t2", "--t3", "--t4", "--t5", "--t6"]


def simplify(pts, tol):
    out = [pts[0]]
    for p in pts[1:]:
        if abs(p[0] - out[-1][0]) + abs(p[1] - out[-1][1]) >= tol:
            out.append(p)
    return out


def build_html(cfg):
    gc_file = CACHE / "geocode-cache.json"
    cache = json.load(open(gc_file, encoding="utf-8")) if gc_file.exists() else {}
    places = [dict(p, **geocode(p, cache)) for p in cfg["places"]]
    json.dump(cache, open(gc_file, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    lons, lats = [p["lon"] for p in places], [p["lat"] for p in places]
    px, py = max(1.2, (max(lons) - min(lons)) * 0.1), max(0.8, (max(lats) - min(lats)) * 0.1)
    x0, x1, y0, y1 = min(lons) - px, max(lons) + px, min(lats) - py, max(lats) + py
    k = math.cos(math.radians((y0 + y1) / 2))
    S = 100.0  # svg units per degree of latitude
    X = lambda lon: round((lon - x0) * k * S, 1)
    Y = lambda lat: round((y1 - lat) * S, 1)
    W, H = X(x1), Y(y0)

    visited = {p.get("cc") for p in places if p.get("cc")}
    sf = natural_earth()
    fields = [f[0] for f in sf.fields[1:]]
    land, hi = [], []
    tol = max(x1 - x0, y1 - y0) / 900
    for sr in sf.iterShapeRecords():
        bx = sr.shape.bbox
        if bx[2] < x0 - 2 or bx[0] > x1 + 2 or bx[3] < y0 - 2 or bx[1] > y1 + 2:
            continue
        rec = dict(zip(fields, sr.record))
        cc = rec.get("ISO_A2_EH") or rec.get("ISO_A2")
        parts = list(sr.shape.parts) + [len(sr.shape.points)]
        d = []
        for a, b in zip(parts[:-1], parts[1:]):
            ring = sr.shape.points[a:b]
            rx = [q[0] for q in ring]; ry = [q[1] for q in ring]
            if max(rx) < x0 - 1 or min(rx) > x1 + 1 or max(ry) < y0 - 1 or min(ry) > y1 + 1:
                continue
            ring = simplify(ring, tol)
            if len(ring) < 4:
                continue
            d.append("M" + "L".join(f"{X(q[0])},{Y(q[1])}" for q in ring) + "Z")
        if d:
            (hi if cc in visited else land).append("".join(d))

    types = list(dict.fromkeys(p.get("type", "景點") for p in places))
    tok = {t: TYPE_TOKENS[i % len(TYPE_TOKENS)] for i, t in enumerate(types)}
    feats = [{"n": p["label"], "c": p.get("city", ""), "t": p.get("type", "景點"), "x": X(p["lon"]), "y": Y(p["lat"]),
              "g": gmaps(p), "u": p.get("url", ""), "note": p.get("note", ""), "k": tok[p.get("type", "景點")]}
             for p in places]
    cities = list(dict.fromkeys(f["c"] for f in feats))
    name = escape(cfg.get("name", "地點地圖"))
    sub = escape(cfg.get("subtitle", ""))
    tpl = (Path(__file__).parent / "places_page_template.html").read_text(encoding="utf-8")
    html = (tpl.replace("{{NAME}}", name).replace("{{SUBTITLE}}", sub)
            .replace("{{W}}", str(W)).replace("{{H}}", str(H))
            .replace("{{LAND}}", "".join(f'<path d="{d}"/>' for d in land))
            .replace("{{HI}}", "".join(f'<path d="{d}"/>' for d in hi))
            .replace("{{DATA}}", json.dumps({"places": feats, "cities": cities,
                                              "types": [{"t": t, "k": tok[t]} for t in types]}, ensure_ascii=False)))
    return html


def main(src, dst):
    html = build_html(json.load(open(src, encoding="utf-8")))
    Path(dst).write_text(html, encoding="utf-8")
    print(dst, f"{len(html)//1024} KB")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
