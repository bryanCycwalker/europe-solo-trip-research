# v4 enrichment brief — one agent per variant

You are improving ONE file, `variant_<ID>.json`, in this folder. Read `SCHEMA.md` (v3 schema) and this brief first,
and `shared.json` for operator ids. A backup is in `backup_v3/`. Do NOT change the route: dates, bases, sleeps, the
city-to-city `move` of each day, and the city ids stay as they are. All text in Traditional Chinese (Taiwan usage).

The traveller: Taiwanese, solo, summer 2027, especially wants 世界遺產、峽灣、城堡.
**Fixed rule: recommend sights that fit those interests; where the interest says nothing (a museum day, an old-town
afternoon), recommend the most popular sights of that city** (official tourism board top lists, Tripadvisor/Google top).

## 1. Every day gets `slots` (both directions)
Add to every day object:
```
"slots": [
  {"when": "上午|中午|下午|傍晚|晚上|全天", "text": "一句話，說要做什麼",
   "places": ["<pid>", …],          // the sights of this slot, in order (may be [])
   "move": "day" | MOVE | null }    // "day" = this slot is the day's city-to-city move (day.move);
]                                   // MOVE = local transport in this slot (same shape as SCHEMA move)
```
- Split 上午 / 下午 (and 晚上 when useful) unless the day is truly one activity (then one 全天 slot, e.g. Norway in a
  Nutshell, Preikestolen hike — but still put the bus/boat as a slot move).
- A travel day: the slot with the train/ferry/flight has `"move": "day"`; sights before/after go in their own slots.
- Name concrete sights. "博物館日" is not enough: say which museums (e.g. Oslo: check 2027 status of the Viking
  ship collections — the Museum of the Viking Age — then Fram / Kon-Tiki / Norsk Folkemuseum / Akershus etc.).
  "下午老城" is not enough: list the old-town sights (Stockholm Gamla stan: 皇宮、大教堂、大廣場、諾貝爾獎博物館…).
- Each sight in a slot must be a place in `places` (add new places as needed). Check opening days/hours for that date
  (Monday closures, summer hours) and put the closing day in the place `note` if it matters.
- Local transport that needs booking (e.g. the direct bus to Preikestolen, Lysefjord boats, Fløibanen, island ferries)
  goes as a slot MOVE with an operator id. Operators not in `shared.json` go in a new top-level
  `"operators": {"<oid>": {"name","url" (booking page),"mode","stability","punctuality","strikes","note"}}` in your
  variant file (stability may be "普通" with note "估計" if you cannot find data).
- Keep `day.places` = all pids of the day's slots, in order (the day map uses it). Keep `day.text` as a one-line summary.

## 2. Must-have popular sights (when the variant spends time in that city)
Riga: House of the Blackheads (黑頭宮). Oslo: City Hall (奧斯陸市政廳). Stockholm: City Hall (斯德哥爾摩市政廳; tower
and guided tours are timed tickets — note it). Plus each base's top popular sights that fit the time available.

## 3. Names: established names only
- `label` = the established Traditional Chinese name (zh.wikipedia zh-tw, Taiwan travel sources). If there is no
  established Chinese name, use the original name. Never invent a literal translation. Known bad example:
  "看廚房砲台" for Tallinn's Kiek in de Kök — use the original name ("Kiek in de Kök 砲塔"), not a made-up meaning.
- Add `"orig": "<local or English official name>"` to EVERY place.
- Review all existing labels in your file (places, also names inside text/daytrips/pitfalls) for this problem.

## 4. Links
- Every place `url` = the official site (sight / operator / municipality). Verify each URL you add or keep with a quick
  HTTP check (python `requests`, User-Agent "europe-solo-trip-research-skill/1.0 (+https://europesolo.com)", follow redirects; 200–399 ok;
  403/429 from bot protection: keep but say so in your report). If there is no official site, set `"url": ""`
  (the site then links Google Maps). Prefer the English (or Chinese if it exists) language version of the official site.
- `query` must be geocodable in OpenStreetMap Nominatim: "Official name, City, Country".

## 5. Day trips: tour platform keywords
For each `daytrips` item where guided tours plausibly exist, add `"tour_kw": "<short English keyword>"` (GetYourGuide
search) and `"tour_kw_zh": "<short Chinese keyword>"` (Klook/KKday search), e.g. "Preikestolen" / "布道石".

## 6. Finish
Run `python -I <skill>/scripts/check_trip_variant.py variant_<ID>.json shared.json` until it prints OK. Report (≤ 250 words): new places,
renamed labels (old → new), URLs that failed or are bot-blocked, new operators, anything ❓.
Never book, log in, or enter personal data. Only use generic search terms in web requests.

## Token budget
Reuse the run's `facts.json` (do not re-verify what it already has), check links in one batch script by status code only, read search snippets before opening pages, and open pages with a field-specific question. Keep your final report under 150 words.
