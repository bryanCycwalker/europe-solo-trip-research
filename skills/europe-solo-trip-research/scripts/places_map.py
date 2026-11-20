"""Clickable map of every place in the plan, for the "📍 地點地圖" section.

Usage:
    python places_map.py places.json out_dir

places.json:
{
  "title": "北歐＋波羅的海 地點地圖",
  "places": [
    {"label": "克倫堡", "query": "Kronborg, Helsingør", "city": "哥本哈根", "type": "城堡",
     "url": "https://kronborg.dk/en"},              # url = official / europesolo link (optional)
    {"label": "...", "lat": 59.32, "lon": 18.07, "city": "...", "type": "..."}
  ]
}
type is free text (世界遺產 / 城堡 / 峽灣 / 景點 / 車站 / 碼頭 / 住宿區 ...), used for colours and grouping.

Writes to out_dir:
  places_map.html   interactive map (Leaflet + OpenStreetMap tiles). Click a marker →
                    Google 地圖 / 官網 links. Opens in any browser, no account needed.
  places.kml        import into Google My Maps (mymaps.google.com → 建立地圖 → 匯入) if the
                    user wants their own Google map.
  places_table.md   the markdown table for the answer: each name links to a Google Maps search.
Coordinates come from OpenStreetMap (Nominatim) and share route_map.py's cache.
"""
import json, sys
# Windows consoles (cp950 etc.) cannot print every place name; never crash on a print
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(errors="backslashreplace")
    except Exception: pass
from html import escape
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).parent))
from route_map import geocode, CACHE  # noqa: E402

PALETTE = ["#c0392b", "#1f6fb2", "#27ae60", "#8e44ad", "#d35400", "#16a085", "#7f8c8d", "#b7950b"]


def gmaps(p):
    # Google Maps URLs API (no key): a search for the name opens the place panel (photos, hours, reviews)
    q = p.get("gquery") or p.get("query") or f'{p["label"]} {p.get("city", "")}'
    return "https://www.google.com/maps/search/?api=1&query=" + quote(q)


def main(src, out_dir):
    cfg = json.load(open(src, encoding="utf-8"))
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    gc_file = CACHE / "geocode-cache.json"
    cache = json.load(open(gc_file, encoding="utf-8")) if gc_file.exists() else {}
    places = [dict(p, **geocode(p, cache)) for p in cfg["places"]]
    json.dump(cache, open(gc_file, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    types = list(dict.fromkeys(p.get("type", "景點") for p in places))
    color = {t: PALETTE[i % len(PALETTE)] for i, t in enumerate(types)}
    feats = [{"n": p["label"], "c": p.get("city", ""), "t": p.get("type", "景點"), "lat": p["lat"], "lon": p["lon"],
              "g": gmaps(p), "u": p.get("url", ""), "col": color[p.get("type", "景點")]} for p in places]
    title = escape(cfg.get("title", "地點地圖"))
    legend = "".join(f'<span><i style="background:{color[t]}"></i>{escape(t)}</span>' for t in types)
    html_doc = f"""<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>html,body{{margin:0;height:100%;font-family:"Microsoft JhengHei","Noto Sans TC",sans-serif}}
#map{{position:absolute;top:44px;bottom:0;left:0;right:0}}
header{{height:44px;display:flex;align-items:center;gap:14px;padding:0 12px;font-size:14px;overflow-x:auto;white-space:nowrap;background:#fff;border-bottom:1px solid #ddd}}
header b{{font-size:15px}} header i{{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:4px}}
.pop a{{display:inline-block;margin:4px 8px 0 0}}</style></head><body>
<header><b>{title}</b>{legend}</header><div id="map"></div>
<script>
const P={json.dumps(feats, ensure_ascii=False)};
const map=L.map('map');
L.tileLayer('https://tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png',{{maxZoom:19,
 attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'}}).addTo(map);
const esc=s=>s.replace(/[&<>"]/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}}[c]));
const b=[];
for(const p of P){{
 const m=L.circleMarker([p.lat,p.lon],{{radius:7,color:'#fff',weight:2,fillColor:p.col,fillOpacity:.95}}).addTo(map);
 m.bindTooltip(p.n);
 m.bindPopup('<div class="pop"><b>'+esc(p.n)+'</b><br>'+esc(p.c)+'｜'+esc(p.t)+'<br><a target="_blank" rel="noopener" href="'+p.g+'">Google 地圖</a>'+
  (p.u?'<a target="_blank" rel="noopener" href="'+esc(p.u)+'">官網／訂票</a>':'')+'</div>');
 b.push([p.lat,p.lon]);
}}
map.fitBounds(b,{{padding:[30,30]}});
</script></body></html>"""
    (out / "places_map.html").write_text(html_doc, encoding="utf-8")

    kml = ['<?xml version="1.0" encoding="UTF-8"?>', '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>',
           f"<name>{title}</name>"]
    for t in types:
        kml.append(f"<Folder><name>{escape(t)}</name>")
        for p in [f for f in feats if f["t"] == t]:
            desc = escape(f'{p["c"]} {p["u"]}'.strip())
            kml.append(f'<Placemark><name>{escape(p["n"])}</name><description>{desc}</description>'
                       f'<Point><coordinates>{p["lon"]},{p["lat"]},0</coordinates></Point></Placemark>')
        kml.append("</Folder>")
    kml.append("</Document></kml>")
    (out / "places.kml").write_text("\n".join(kml), encoding="utf-8")

    cities = list(dict.fromkeys(p["c"] for p in feats))
    rows = ["| 城市 | 地點（點名稱開 Google 地圖） |", "|---|---|"]
    for c in cities:
        rows.append(f"| {c} | " + "、".join(f'[{p["n"]}]({p["g"]})' for p in feats if p["c"] == c) + " |")
    (out / "places_table.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(out / "places_map.html", out / "places.kml", out / "places_table.md", len(feats), "places")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
