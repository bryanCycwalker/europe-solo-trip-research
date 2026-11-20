"""Draw a trip route map for the europe-solo-trip-research skill.

Base map : Natural Earth 1:10m Admin-0 countries (naturalearthdata.com, public domain),
           downloaded once from the official CDN and cached.
Places   : OpenStreetMap data via Nominatim (OSM's official geocoder), 1 request/s,
           cached. Every point records its OSM type/id so it can be traced back.

Usage:
    python route_map.py trip.json out.png

trip.json:
{
  "title": "北歐＋波羅的海 30 晚（示意日期）",
  "stops": [                       # bases in travel order
    {"label": "哥本哈根", "query": "København, Danmark", "nights": 4},
    {"label": "奧斯陸", "query": "Oslo, Norge", "nights": 2, "offset": [0.3, 0.2]},
    {"label": "...", "lat": 60.39, "lon": 5.32}          # explicit coords skip geocoding
  ],
  "legs": [                        # i -> i+1 by default; mode: train|ferry|night_ferry|flight|bus
    {"from": 0, "to": 1, "mode": "night_ferry", "via": [[12.7, 56.2], [11.4, 57.7], [10.6, 59.0]]}
  ],                               # "via" = [lon, lat] waypoints so a ferry line stays at sea
  "daytrips": [                    # optional, drawn as small hollow dots from their base
    {"label": "克倫堡", "query": "Kronborg, Helsingør", "base": 0, "offset": [4, -9]}
  ]
}
Nothing personal is ever sent: only place names go to Nominatim, with a generic User-Agent.
"""
import json, math, os, sys, time, zipfile
# Windows consoles (cp950 etc.) cannot print every place name; never crash on a print
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(errors="backslashreplace")
    except Exception: pass
from pathlib import Path

import requests
import shapefile  # pyshp
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Polygon
from matplotlib.collections import PatchCollection

CACHE = Path(os.environ.get("EUROPE_TRIP_CACHE", Path.home() / ".cache" / "europe-solo-trip-research"))
NE_URL = "https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_0_countries.zip"  # naturalearthdata.com download target
NOMINATIM = "https://nominatim.openstreetmap.org/search"
UA = {"User-Agent": "europe-solo-trip-research-skill/1.0 (+https://europesolo.com; route map)"}

MODES = {  # colour, linestyle, linewidth, legend
    "train":       ("#c0392b", "-",  2.2, "火車"),
    "bus":         ("#8e44ad", "-.", 2.0, "巴士"),
    "ferry":       ("#1f6fb2", "--", 2.0, "渡輪"),
    "night_ferry": ("#0b3d6e", "--", 2.6, "夜船"),
    "flight":      ("#555555", ":",  1.8, "飛機"),
}


def cjk_font():
    for name in ["Microsoft JhengHei", "Noto Sans CJK TC", "Noto Sans TC", "PingFang TC",
                 "Heiti TC", "Microsoft YaHei", "Noto Sans CJK SC", "SimHei"]:
        if any(f.name == name for f in font_manager.fontManager.ttflist):
            return name
    return None


def natural_earth():
    CACHE.mkdir(parents=True, exist_ok=True)
    z = CACHE / "ne_10m_admin_0_countries.zip"
    if not z.exists():
        r = requests.get(NE_URL, headers=UA, timeout=120)
        r.raise_for_status()
        z.write_bytes(r.content)
    d = CACHE / "ne_10m_admin_0_countries"
    if not d.exists():
        zipfile.ZipFile(z).extractall(d)
    shp = next(d.glob("*.shp"))
    return shapefile.Reader(str(shp), encoding="utf-8")


def geocode(item, cache):
    if "lat" in item and "lon" in item:
        return {"lat": float(item["lat"]), "lon": float(item["lon"]), "osm": "manual", "cc": item.get("cc", "")}
    q = item["query"]
    if q not in cache:
        time.sleep(1.1)  # Nominatim usage policy: max 1 request per second
        r = requests.get(NOMINATIM, params={"q": q, "format": "jsonv2", "limit": 1, "addressdetails": 1},
                         headers=UA, timeout=30)
        r.raise_for_status()
        res = r.json()
        if not res:
            raise SystemExit(f"OSM/Nominatim found nothing for: {q!r} — give a more specific query or lat/lon")
        h = res[0]
        cache[q] = {"lat": float(h["lat"]), "lon": float(h["lon"]),
                    "osm": f'{h["osm_type"]}/{h["osm_id"]}', "display": h["display_name"],
                    "cc": h.get("address", {}).get("country_code", "").upper()}
    return cache[q]


def arc(p, q, bend=0.18, n=40):
    (x1, y1), (x2, y2) = p, q
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    dx, dy = x2 - x1, y2 - y1
    cx, cy = mx - dy * bend, my + dx * bend
    xs, ys = [], []
    for i in range(n + 1):
        t = i / n
        xs.append((1 - t) ** 2 * x1 + 2 * (1 - t) * t * cx + t * t * x2)
        ys.append((1 - t) ** 2 * y1 + 2 * (1 - t) * t * cy + t * t * y2)
    return xs, ys


def main(cfg_path, out_path):
    cfg = json.load(open(cfg_path, encoding="utf-8"))
    gc_file = CACHE / "geocode-cache.json"
    CACHE.mkdir(parents=True, exist_ok=True)
    cache = json.load(open(gc_file, encoding="utf-8")) if gc_file.exists() else {}

    stops = [dict(s, **geocode(s, cache)) for s in cfg["stops"]]
    trips = [dict(t, **geocode(t, cache)) for t in cfg.get("daytrips", [])]
    json.dump(cache, open(gc_file, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    pts = stops + trips
    lons, lats = [p["lon"] for p in pts], [p["lat"] for p in pts]
    pad_x = max(1.5, (max(lons) - min(lons)) * 0.12)
    pad_y = max(1.0, (max(lats) - min(lats)) * 0.12)
    # extra room on the right for the labels, which are drawn to the right of each dot
    x0, x1, y0, y1 = min(lons) - pad_x, max(lons) + pad_x * 2.2, min(lats) - pad_y, max(lats) + pad_y

    font = cjk_font()
    if font:
        plt.rcParams["font.family"] = font
    fig, ax = plt.subplots(figsize=(9, 9 * (y1 - y0) / ((x1 - x0) * math.cos(math.radians((y0 + y1) / 2)))))
    ax.set_facecolor("#dcebf5")

    visited = {p["cc"] for p in stops if p.get("cc")}
    sf = natural_earth()
    fields = [f[0] for f in sf.fields[1:]]
    land, hi = [], []
    for sr in sf.iterShapeRecords():
        bx = sr.shape.bbox
        if bx[2] < x0 or bx[0] > x1 or bx[3] < y0 or bx[1] > y1:
            continue
        rec = dict(zip(fields, sr.record))
        cc = rec.get("ISO_A2_EH") or rec.get("ISO_A2")
        parts = list(sr.shape.parts) + [len(sr.shape.points)]
        for a, b in zip(parts[:-1], parts[1:]):
            poly = Polygon(sr.shape.points[a:b], closed=True)
            (hi if cc in visited else land).append(poly)
    ax.add_collection(PatchCollection(land, facecolor="#f4f1ea", edgecolor="#a9a39a", linewidth=0.5))
    ax.add_collection(PatchCollection(hi, facecolor="#fbf3d9", edgecolor="#8c8273", linewidth=0.7))

    used = set()
    legs = cfg.get("legs") or [{"from": i, "to": i + 1, "mode": "train"} for i in range(len(stops) - 1)]
    for leg in legs:
        a, b = stops[leg["from"]], stops[leg["to"]]
        col, ls, lw, _ = MODES[leg["mode"]]
        used.add(leg["mode"])
        p, q = (a["lon"], a["lat"]), (b["lon"], b["lat"])
        if leg.get("via"):
            path = [p] + [tuple(v) for v in leg["via"]] + [q]
            xs, ys = [v[0] for v in path], [v[1] for v in path]
        else:
            xs, ys = arc(p, q, 0.22) if leg["mode"] == "flight" else arc(p, q, 0.04)
        ax.plot(xs, ys, color=col, linestyle=ls, linewidth=lw, zorder=3, solid_capstyle="round")

    for t in trips:
        b = stops[t["base"]]
        ax.plot([b["lon"], t["lon"]], [b["lat"], t["lat"]], color="#777", linewidth=0.8, linestyle=(0, (1, 2)), zorder=3)
        ax.scatter(t["lon"], t["lat"], s=22, facecolor="white", edgecolor="#555", linewidth=1, zorder=4)
        ax.annotate(t["label"], (t["lon"], t["lat"]), xytext=t.get("offset", (4, -9)), textcoords="offset points",
                    fontsize=7.5, color="#444", zorder=6)

    for i, s in enumerate(stops, 1):
        ax.scatter(s["lon"], s["lat"], s=150, color="#222", zorder=5)
        ax.annotate(str(i), (s["lon"], s["lat"]), ha="center", va="center", color="white",
                    fontsize=7.5, fontweight="bold", zorder=6)
        dx, dy = s.get("offset", [0.25, 0.18])
        nights = f"（{s['nights']}晚）" if s.get("nights") else ""
        ax.annotate(f"{s['label']}{nights}", (s["lon"] + dx, s["lat"] + dy), fontsize=10,
                    fontweight="bold", color="#222", zorder=6,
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.75))

    handles = [plt.Line2D([], [], color=MODES[m][0], linestyle=MODES[m][1], linewidth=MODES[m][2], label=MODES[m][3])
               for m in MODES if m in used]
    if trips:
        handles.append(plt.Line2D([], [], color="#777", linestyle=(0, (1, 2)), marker="o", markerfacecolor="white",
                                  markeredgecolor="#555", markersize=5, label="一日遊"))
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.01), ncol=len(handles),
              fontsize=9, frameon=False)
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect(1 / math.cos(math.radians((y0 + y1) / 2)))
    ax.set_xticks([]); ax.set_yticks([])
    if cfg.get("title"):
        ax.set_title(cfg["title"], fontsize=13, fontweight="bold")
    fig.text(0.01, 0.005, "底圖：Natural Earth（1:10m）｜地點：© OpenStreetMap contributors（ODbL），經 Nominatim 查詢｜路線為示意，非實際軌道或航道",
             fontsize=6.5, color="#555")
    fig.tight_layout()
    fig.savefig(out_path, dpi=160)

    side = Path(out_path).with_suffix(".points.json")
    json.dump({"stops": [{k: s[k] for k in ("label", "lat", "lon", "osm") if k in s} for s in stops],
               "daytrips": [{k: t[k] for k in ("label", "lat", "lon", "osm") if k in t} for t in trips]},
              open(side, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(out_path, side)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
