# Candidate-pool research brief (Nordic + Baltic solo trip, summer 2027)

You are filling a data file that a trip website uses to re-plan days in the browser when the traveller moves their dates.
The window is **2027-06-14 to 2027-09-15** (the planned trip is 7/14–8/15; the traveller may move it up to a month either way).
Traveller: solo, from Taiwan, interests **世界遺產, 峽灣, 城堡** (castles and palaces count). Otherwise rank by popularity.

## Ground rules
- **Save tokens without changing results** (see 13-search-economy.md): read the run's `facts.json` first and do not re-check anything already there with a status and source; read search-result snippets before opening pages; when you open a page, ask only for the fields below; prefer one official page that answers many items (timetable PDF, official API, "plan your visit" page). Report back in ≤150 words and put details in the file.
- Official sources first (attraction / operator websites). Aggregators and blogs only as 🔸.
- 2027 hours and prices are mostly unpublished: use the latest published (2026) and say so in `status`, e.g. "🔸 2026 價" or "✅ 2026 官網".
- Never invent numbers. Unknown → `null` and status "❓".
- Mark every fact block with a status: ✅ official confirmed｜🔸 unofficial or prior-year｜❓ unable to confirm.
- Read-only research: do not book, log in, enter personal data, or solve CAPTCHAs. Generic user agent. Sites returning 403: note "⚠️ 擋自動檢查" and move on.
- Names: established Traditional Chinese (Taiwan) name if one exists, else keep the original name. Always give `orig`.
- Write valid JSON (UTF-8, `ensure_ascii=False`), then load it with Python to verify it parses before finishing.
- Keep each `note` to one short sentence in Traditional Chinese.

## Inventory
`pool/current_inventory.json` lists the cities and every place the current plans already use (`places[cityId][].label`).
**Cover every existing place** (set `"existing": true` and `"key"` = its exact `label`), then add **new candidates**: enough that a stay
gets 1–3 extra good days, about 5–10 per main city, including half-day or day trips from that base. Prefer things matching the interests,
then the city's most popular sights. Don't add places that are closed for the whole window.

## Sights file schema (`pool/sights_<group>.json`)
```json
{
  "checked": "2026-11-19",
  "cities": {
    "oslo": {
      "sights": [
        {
          "key": "奧斯陸市政廳", "existing": true,
          "label": "奧斯陸市政廳", "orig": "Oslo rådhus",
          "type": "景點", "tags": ["博物館"],
          "score": 8,
          "url": "https://…", "query": "Oslo rådhus, Oslo, Norway",
          "daytrip": null,
          "open": { "season": null, "closed_wd": [], "hours": "09:00–16:00", "notes": "婚禮時段部分廳關閉", "closures_2027": null, "status": "✅ 2026 官網" },
          "crowd": { "level": 2, "peak": "11–14 點", "book": "現場", "status": "🔸" },
          "dur_h": 1,
          "price": { "adult": 0, "cur": "NOK", "twd": 0, "free_with": [], "status": "✅" },
          "best_time": "開門就去",
          "note": "諾貝爾和平獎頒獎地，壁畫大廳"
        }
      ]
    }
  }
}
```
Field rules:
- `type`: one of 世界遺產｜城堡｜宮殿｜峽灣｜博物館｜健行｜教堂｜市場｜公園｜觀景｜老城｜景點.
- `tags`: every interest category that applies, from 世界遺產, 峽灣, 城堡, 博物館, 健行 (宮殿 counts as 城堡). A castle that is a World Heritage site gets both.
- `score`: 1–10, how much a first-time visitor with these interests would regret skipping it (10 = city icon).
- `daytrip`: null when in town; otherwise `{"from": "<base cityId>", "travel_h": 1.5 (one way), "mode": "train|bus|ferry|scenic|tour|car", "how": "short Chinese text", "url": "operator page"}`.
- `open.season`: null = all year, else a list of `["MM-DD","MM-DD"]` ranges when it is open (or when the access transport runs). Must reflect the 6/14–9/15 window precisely: e.g. a bus that stops 9/1 → `[["05-15","08-31"]]`.
- `open.closed_wd`: weekdays closed in that window, 0 = Sunday … 6 = Saturday.
- `open.hours`: summer hours as text; if hours change inside the window, write both ("6–8 月 10–18；9 月 10–16").
- `crowd.level`: 1 quiet｜2 busy at peaks｜3 always crowded / sells out. `crowd.book`: 現場｜建議預約｜必須預約 (+ how far ahead if known).
- `dur_h`: typical visit length in hours, including a day trip's on-site time (travel goes in `daytrip.travel_h`).
- `price`: adult price in local currency + `twd` (use 1 EUR=35, 1 NOK=3.0, 1 SEK=3.1, 1 DKK=4.7 TWD; the site will rescale). 0 if free.
