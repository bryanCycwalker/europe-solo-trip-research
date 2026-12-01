"""Build the multi-variant trip website (cards → route detail with 順遊／逆遊／並排比較, day-slider map).

Usage:
    python trip_site.py site.json out.html

site.json:
{
  "name": "北歐波羅的海獨旅計畫",
  "subtitle": "2027 夏季 30 晚｜示意日期 7/14–8/15",
  "defaults": "依你的回答規劃；未回答的部分用預設：…",
  "legend": "✅ 官網已確認｜🔸 非官方｜❓ 未能確認｜難度 🔥🔴🟡🟢",
  "checked": "2026-11-19",
  "variants": ["variant_A.json", "variant_B.json", …],     # paths relative to site.json (schema: references/10-trip-site.md)
  "shared": "shared.json",
  "photos": "photos/",                                      # folder from fetch_photos.py (<id>.jpg + credits.json)
  "tier": "save",                                           # budget level the page opens on (save|mid|comfort) = the intake's money answer
  "interests": [{"emoji": "🏛️", "label": "世界遺產", "match": "世界遺產"}, …]  # categories the reader named in the intake;
                                                            # counted on the home cards (match = regex on place type + label)
}
Cities and places are geocoded with OpenStreetMap/Nominatim (cached, shared with route_map.py; give lat/lon to skip).
Basemap = Natural Earth 1:10m countries clipped to the trip, as inline SVG (Artifact pages can't load map tiles).
Photos are embedded as data: URIs so the page is one self-contained file.
"""
import base64, json, math, sys
# Windows consoles (cp950 etc.) cannot print every place name; never crash on a print
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(errors="backslashreplace")
    except Exception: pass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from route_map import geocode, natural_earth, CACHE  # noqa: E402
from places_page import simplify  # noqa: E402


def normalize_cities(v, shared, variants, aliases):
    """Different researchers may name the same city differently (cph vs copenhagen).
    Map every city id onto the shared data's ids, using explicit aliases first, then the city label."""
    known = set((shared.get("city_checks") or {}).keys()) | {f.get("city") for f in shared.get("festivals", [])}
    by_label = {}
    for other in variants:
        for cid, c in other["cities"].items():
            if cid in known:
                by_label.setdefault(c["label"].split("（")[0], cid)
    m = {}
    for cid, c in v["cities"].items():
        new = aliases.get(cid) or (cid if cid in known else by_label.get(c["label"].split("（")[0], cid))
        m[cid] = new
    if all(k == n for k, n in m.items()):
        return v
    fix = lambda x: m.get(x, x)
    v["cities"] = {fix(k): c for k, c in v["cities"].items()}
    for p in v["places"].values():
        p["city"] = fix(p.get("city"))
    for t in v.get("daytrips", []):
        t["base"] = fix(t.get("base"))
    for d in v["directions"].values():
        for day in d["days"]:
            day["base"] = fix(day.get("base"))
            if day.get("sleep") not in (None, "night_ferry", "night_train", "plane"):
                day["sleep"] = fix(day["sleep"])
            for mv in [day.get("move")] + [s.get("move") for s in day.get("slots", [])]:
                if isinstance(mv, dict):
                    mv["from"] = fix(mv.get("from")); mv["to"] = fix(mv.get("to"))
    return v


def load_pool(root, cfg):
    """Candidate pool (pool/sights_*.json, pool/legs.json, pool/budget.json): sights with opening season and weekdays,
    crowd, visit length and price, so the page can re-plan days in the browser when dates move. Schema: references/12-pool.md."""
    pdir = root / cfg.get("pool", "pool")
    sights, legs, budget = {}, [], {}
    if not pdir.exists():
        return {"sights": sights, "legs": legs, "budget": budget}
    for f in sorted(pdir.glob("sights_*.json")):
        try:
            data = json.load(open(f, encoding="utf-8"))
        except Exception as e:  # a half-written file must not break the build
            print("skip pool file", f.name, e); continue
        for cid, c in (data.get("cities") or {}).items():
            sights.setdefault(cid, []).extend(c.get("sights") or [])
    if (pdir / "legs.json").exists():
        legs = json.load(open(pdir / "legs.json", encoding="utf-8")).get("legs", [])
    if (pdir / "budget.json").exists():
        budget = json.load(open(pdir / "budget.json", encoding="utf-8"))
    return {"sights": sights, "legs": legs, "budget": budget}


POOL_KEYS = ("tags", "score", "daytrip", "open", "crowd", "dur_h", "price", "best_time")


def attach_pool(v, pool, aliases):
    """Give each place its pool facts (matched by city + label); add the pool's extra sights for this route's cities
    as candidates (`cand: true`), which the page only shows once the re-planner puts them into a day."""
    fix = lambda c: aliases.get(c, c)
    by_label = {}
    for cid, ss in pool["sights"].items():
        for s in ss:
            by_label.setdefault((fix(cid), s.get("key") or s.get("label")), s)
            by_label.setdefault((fix(cid), s.get("label")), s)
    used = set()
    for pid, p in v["places"].items():
        s = by_label.get((p.get("city"), p.get("label")))
        if s:
            p["pool"] = {k: s.get(k) for k in POOL_KEYS}
            used.add(id(s))
    n = 0
    for cid, ss in pool["sights"].items():
        cid = fix(cid)
        for s in ss:
            base = (s.get("daytrip") or {}).get("from")
            home = fix(base) if base else cid
            if id(s) in used or s.get("existing") or home not in v["cities"]:
                continue
            n += 1
            v["places"][f"x{n}_{home}"] = {"label": s.get("label"), "orig": s.get("orig"), "type": s.get("type", "景點"),
                                         "city": home, "url": s.get("url"), "query": s.get("query") or s.get("orig") or s.get("label"),
                                         "note": s.get("note", ""), "cand": True, "pool": {k: s.get(k) for k in POOL_KEYS},
                                         **({"lat": s["lat"], "lon": s["lon"]} if s.get("lat") and s.get("lon") else {})}
    return n


def main(cfg_path, out_path):
    cfg_path = Path(cfg_path)
    root = cfg_path.parent
    cfg = json.load(open(cfg_path, encoding="utf-8"))
    variants = [json.load(open(root / f, encoding="utf-8")) for f in cfg["variants"]]
    shared = json.load(open(root / cfg["shared"], encoding="utf-8")) if cfg.get("shared") and (root / cfg["shared"]).exists() else {}

    variants = [normalize_cities(v, shared, variants, cfg.get("city_aliases", {})) for v in variants]
    pool = load_pool(root, cfg)
    for v in variants:
        print(v["id"], "pool candidates", attach_pool(v, pool, cfg.get("city_aliases", {})))
    gc_file = CACHE / "geocode-cache.json"
    cache = json.load(open(gc_file, encoding="utf-8")) if gc_file.exists() else {}
    coords, all_cities = {}, {}
    try:
        for v in variants:
            for cid, c in v["cities"].items():
                all_cities.setdefault(cid, c)
                if c.get("country") in ("台灣", "臺灣") or c.get("offmap"):
                    continue  # home airport: keep it off the European map
                if f"c:{cid}" not in coords:
                    g = geocode(c, cache); coords[f"c:{cid}"] = [g["lon"], g["lat"]]; all_cities[cid]["cc"] = g.get("cc", "")
            for pid, p in v["places"].items():
                try:
                    g = geocode(p, cache); coords[f"p:{v['id']}:{pid}"] = [g["lon"], g["lat"]]
                except SystemExit as e:
                    # pool queries often carry a street address Nominatim can't match: retry with the original name + city
                    cq = (v["cities"].get(p.get("city")) or {}).get("query") or ""
                    try:
                        if not p.get("orig"):
                            raise
                        g = geocode({"query": f'{p["orig"]}, {cq}'.strip(", ")}, cache); coords[f"p:{v['id']}:{pid}"] = [g["lon"], g["lat"]]
                    except SystemExit:  # not found: leave it off the map, keep it in the lists
                        print("skip", pid, e)
    finally:
        json.dump(cache, open(gc_file, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    lons = [c[0] for c in coords.values()]; lats = [c[1] for c in coords.values()]
    x0, x1 = min(lons) - 1.5, max(lons) + 1.5
    y0, y1 = min(lats) - 1.0, max(lats) + 1.0
    k = math.cos(math.radians((y0 + y1) / 2))
    X = lambda lon: round((lon - x0) * k * 100, 1)
    Y = lambda lat: round((y1 - lat) * 100, 1)
    W, H = X(x1), Y(y0)

    visited = {c.get("cc") for c in all_cities.values() if c.get("cc")}
    sf = natural_earth(); fields = [f[0] for f in sf.fields[1:]]
    land, hi, tol = [], [], max(x1 - x0, y1 - y0) / 1100
    for sr in sf.iterShapeRecords():
        bx = sr.shape.bbox
        if bx[2] < x0 - 2 or bx[0] > x1 + 2 or bx[3] < y0 - 2 or bx[1] > y1 + 2:
            continue
        rec = dict(zip(fields, sr.record)); cc = rec.get("ISO_A2_EH") or rec.get("ISO_A2")
        parts = list(sr.shape.parts) + [len(sr.shape.points)]; d = []
        for a, b in zip(parts[:-1], parts[1:]):
            ring = sr.shape.points[a:b]
            rx = [q[0] for q in ring]; ry = [q[1] for q in ring]
            if max(rx) < x0 - 1 or min(rx) > x1 + 1 or max(ry) < y0 - 1 or min(ry) > y1 + 1:
                continue
            ring = simplify(ring, tol)
            if len(ring) >= 4:
                d.append("M" + "L".join(f"{X(q[0])},{Y(q[1])}" for q in ring) + "Z")
        if d:
            (hi if cc in visited else land).append("".join(d))

    photos = {}
    pdir = root / cfg.get("photos", "photos")
    credits = json.load(open(pdir / "credits.json", encoding="utf-8")) if (pdir / "credits.json").exists() else {}
    for v in variants:
        f = pdir / f'{v["id"]}.jpg'
        if f.exists():
            photos[v["id"]] = dict(credits.get(v["id"], {"title": "", "artist": "", "license": "", "page": ""}),
                                   src="data:image/jpeg;base64," + base64.b64encode(f.read_bytes()).decode())

    data = {k: cfg.get(k, "") for k in ("name", "subtitle", "defaults", "legend", "checked", "artifact_url")}
    data.update(band=cfg.get("band"), tier=cfg.get("tier", "mid"), pool={"legs": pool["legs"], "budget": pool["budget"]},
                interests=cfg.get("interests", []), variants=variants, shared=shared, photos=photos, coords=coords, extraCities=all_cities,
                proj={"x0": x0, "y1": y1, "k": k})
    tpl = (Path(__file__).parent / "trip_site_template.html").read_text(encoding="utf-8")
    js = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = (tpl.replace("{{NAME}}", cfg.get("name", "旅行計畫")).replace("{{W}}", str(W)).replace("{{H}}", str(H))
            .replace("{{LAND}}", "".join(f'<path d="{d}"/>' for d in land))
            .replace("{{HI}}", "".join(f'<path d="{d}"/>' for d in hi)).replace("{{DATA}}", js))
    Path(out_path).write_text(html, encoding="utf-8")
    print(out_path, f"{len(html) // 1024} KB", len(variants), "variants", len(coords), "points")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
