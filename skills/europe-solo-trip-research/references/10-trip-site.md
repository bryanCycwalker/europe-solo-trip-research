# 多版本行程網站（卡片 → 順遊／逆遊／並排比較）

## 什麼時候做
**只要排了逐日行程就一定要做**，核心是每日滑桿地圖。
- **預設 1 個版本**（見 14 的規則）：`variants` 只放一個檔案。網站直接打開行程頁，沒有首頁卡片和「回到所有版本」。
  - 逆遊只在反方向真的有好處時才做（機票 open-jaw 價差、船班方向、開賣日、節慶時機）；沒有就只寫 `directions.forward`，網站會藏起「順遊／逆遊／並排」按鈕。
  - 不用照片也可以（`photos` 留空，行程頁橫幅只顯示標題）；候補資料庫 `pool/` 沒有時，改日期仍能平移與增減天數，只是加天時排不出新景點。
  - **預算一定要做**，就算沒建完整候補資料庫也一樣：
    - 寫 `pool/budget.json`：匯率、`season`（例：「 5 月」）、`basis`（怎麼估的）、三個等級的說明、open-jaw 機票，以及各基地的住宿、伙食、市內交通。
    - 寫 `pool/legs.json`（`{"legs": [...]}`）：每段換住宿交通的 `price_twd`。
    - 寫一個 `pool/sights_*.json`：只放已排景點的 `price`，每筆都設 `existing: true`，`key` 等於景點的 `label`。
    - 查不到的價格填 `null`，網站會列成「未知」。
    - site.json 的 `tier` 依確認問題第 6 題設定：能省則省用 `save`、中等用 `mid`、舒適用 `comfort`，網站一打開就顯示那個等級。
  - 一日遊會自動畫成綠色虛線，從基地連到當天去的地方；換住宿的那一天不畫。
- **比較版面**（使用者在兩個以上的目的地或路線之間猶豫，見 14「比較版面」）：一開始就把每個選項都做成完整版本放進 `variants`，`name` 寫「X vs Y」。
- **多個版本**：其他情況只在使用者說「展開 X」時才加。把新版本的 JSON 加進 `variants`，重建並用同一個檔案路徑重新發佈，網站自動出現首頁卡片和版本比較表。
- 省 token：逐日 `slots` 直接從聊天答案的逐日行程轉成 JSON，不要重新研究；地點座標靠 `route_map.py` 的快取。

## 版本怎麼設計
- 使用者要求展開時，最多累積到 4 個版本，每個版本的重點不同，但都要照顧到使用者在第 4 題選的每個主題（只是比重不同）。常見組合：經典全覽、主題 A 深度、主題 B 深度、少換旅館慢遊。
- 每個版本寫 `fit`（適合什麼樣的人），用正面的話，不要寫「你的條件互相衝突」。
- 逆遊（reverse）只在反方向真的有好處時才做。逆遊不是單純把日期倒過來：要確認每段反方向有沒有班次（夜船、挪威縮影的方向）、開賣日、節慶會不會碰上，並在 `why_this_way` 寫出兩個方向各自的好處（例：機票 open-jaw 價差、船班時間、避開某節慶）。
- 一次要展開好幾個版本、研究工作量大時，可以每個版本交給一個 subagent，另一個 subagent 做共用資料（營運公司穩定度、節慶、工具、通票），大家照下面的格式寫 JSON。

## 產生網站
1. 卡片照片：`python <skill>/scripts/fetch_photos.py photos.json <資料夾>/photos`（Wikimedia Commons 的 CC0／公有領域／CC BY／CC BY-SA 照片，橫幅，自動存 credits.json；網站頁尾會列出作者與授權）。看過照片再決定要不要換 `pick` 或指定 `file`。
2. site.json（格式見 `scripts/trip_site.py` 開頭）列出各版本 JSON、shared.json、照片資料夾，以及 `interests`：使用者在確認問題第 4 題（想看什麼）提到的類別，例如世界遺產、峽灣、城堡、博物館、健行。只放使用者提到的類別，`match` 是比對景點 type＋名稱的正規式。
3. `python <skill>/scripts/trip_site.py site.json <資料夾>/<行程>_site.html`
4. 用本機 http 伺服器檢查：首頁卡片、每個版本的順遊／逆遊／並排、每日滑桿地圖、交通穩定度、節慶段落、沒有 console 錯誤。
5. 發佈成私人 Artifact（`icon: "map"`），之後同一路徑重新發佈網址不變。

網站內容：首頁＝照片卡片＋版本比較表；點卡片進入版本頁＝總覽（含路線圖與這個方向的好處）、每日地圖（時間滑桿，滑到某一天就縮放到那天的景點）、行程骨架、交通 rundown（emoji、營運公司、穩定度）、行程準備清單、地雷（依國家）、旅行期間的節慶、一日遊、順遊參考、地點（Google 地圖連結）、實用工具、通票參考。順遊／逆遊／並排比較用按鈕切換。

網站 v4 另外有：
- 並排比較時，每日地圖左右各一張（左順遊、右逆遊），由同一個時間滑桿控制；換天時地圖用動畫「飛」過去（使用者設定減少動態時直接跳）。
- 每天的卡片依 `slots` 分上午／下午，每段下面一行一項列出景點連結與交通（emoji＋路段＋營運商連結）。
- 路線圖用色盲友善的 Okabe–Ito 配色，每種交通也有不同虛線。
- 「節慶」以下的段落（一日遊、地雷、順遊參考、景點地點、實用工具、通票參考）一開始收起來，按「更多內容」或上方目錄才展開。
- 地雷依國家、通票依城市做成卡片，卡片標題有國旗（用 SVG 畫，因為 Windows 會把國旗 emoji 顯示成字母）。
- 一日遊的「跟團」欄自動產生 Klook／KKday（europesolo 合作碼）與 GetYourGuide 的關鍵字搜尋連結（`tour_kw`、`tour_kw_zh`）。
- 外站連結自動翻譯成讀者瀏覽器的語言（Google 翻譯代理，可關掉；Google、訂房訂票平台、europesolo、.tw 網站與網址已含 zh 的頁面不翻）。
- 景點沒有官網時，連結自動改成 Google 地圖。

網站 v5 另外有：
- 首頁卡片固定 2×2（手機一欄）。卡片的文字分層：標籤、標題、一句話、數字格、「適合」。數字格先放使用者的興趣類別（`interests`，順遊行程排到的地點數），再放國家數、換旅館次數、搭火車段數（含觀光火車與一日遊）、搭船段數。
- 每日地圖的順序是：地圖 → 時間滑桿 → 當天行程。
- 行程骨架依國家把整列填上淡色。各色的明度和彩度相同，只換色相（oklch），所以放在一起協調；表格上方有國旗色票。
- 交通 rundown 只列換住宿點的長途交通，包含同一天的第二段（例如上午回卑爾根、晚上搭船離開）。一日遊和市內交通只寫在當天行程裡。
- 通票放在行程骨架下面，預設收起來，只露出一行可以點開的字。內容分成歐洲（跨國）、國家、城市三層，每層都可以單獨收合。
- 順遊參考只有一張表，不分順逆遊方向。「順遊」指順路多停一站，兩個方向都走得到。除了加站，也放「換交通方式」的選項，例如把飛機換成一天的火車：喜歡火車或不想搭飛機的人會很在意這個。
- 總覽路線圖：
  - 再次造訪的城市，第一個編號留在原位，之後的編號緊貼在右邊；標籤寫成「奧斯陸（2＋1）」。
  - 每段線都接到那一次造訪的編號上。
  - 同兩個城市之間有兩段以上的線（去回各一次）時，畫成往兩側彎的弧線。
  - 只途經、不過夜的城市畫成小圓圈，標「（途經）」。
- 改日期：行程骨架表的第一列（出發）和最後一列（回到台灣）有 ◀ ▶ 與 📅 控制，停手 1 秒後重排這條路線，全部在瀏覽器計算。
  - 兩個日期一起挪的部分，整段行程平移。
  - 只挪出發日時，增減第一站的天數；只挪回程日時，增減最後一站的天數。
  - 多出來的天變成「彈性日」。少掉的天先拿彈性日，再拿景點最少的一天，屬於使用者興趣類別的景點以三倍計分。第一站沒得拿就往內一站，每個住宿點至少留一晚。
  - 橫幅列出拿掉了哪天、哪些景點。
  - 星期幾變了的話，提醒使用者重新查休館日；寫了「週X」的那天在每日地圖標 🔸。
  - 行程準備清單的日期跟著平移，並註明要再確認。
  - 選好的日期存在 localStorage。主頁的副標題會換成新日期與晚數，其他路線要點開時才重排。
  - 不會重新查票價、班次、開賣日，文字裡寫死的日期也不會改，橫幅上要寫明。
- 外站連結的翻譯直接改寫 `href`，原網址存在 `data-o`。不能在點擊時才換網址，因為 Artifact 頁面的外框會先處理點擊，用的是原本的網址。

網站 v6：候補資料庫、骨架區間、預算
- **候補資料庫**（`pool/`，研究 brief 與格式見 `references/12-pool.md`）：
  - 景點：每個基地城市都有，包含已排進行程的和候補的，每筆記錄四層資訊：開放季節與每週休館日、人潮、停留時間、票價。另記興趣標籤與熱門度分數。
  - 交通：`legs.json` 記營運季節、班次、時長、票價與開賣規則。
  - 預算：`budget.json` 記匯率，以及各城市住宿、伙食、市內交通的三個等級，和長途機票的 open-jaw 價格。
  - 研究時一組城市交給一個 agent，交通和預算各一個 agent。
- **日期範圍**：可以挪到原訂出發日前一個月到原訂回程日後一個月，總長不超過 89 晚（申根 90/180 天）。
- **骨架區間**（site.json `band`，例如 `[25, 35]`）：
  - **區間內**：在網頁上直接重排。
    - 多出的一天加到「最好的候補最有價值」的城市，從候補填一天：一日遊，或在城內排約 7 小時，分上午／下午。
    - 少掉的一天拿整趟裡最不值的一天，2 晚以下的城市受保護。
    - 新日期休館的景點，先試著和同城市的另一天對調；換不掉就標 ⚠️，並列出這天有開的替代景點。
    - 交通不在營運季時也會標出來。
  - **超出區間**：先跳出警示框，可選「回到最接近的可用日期」，或「請 Claude 重做這條路線」。後者會產生一段請求並複製，貼回對話後，由 agent 研究新區間的骨架、候補、交通和預算，重做後發布到同一個網址（site.json `artifact_url`）。網頁本身不能呼叫 agent，所以要經過複製貼上。
- **預算**：
  - 「預算估算」段落放在節慶下面，有省錢、中等、舒適三個等級可切換。
  - 分 8 類：機票、住宿、交通、門票、體驗、伙食、紀念品、雜支。
  - 查不到價格的項目列為「未知」，不算進合計。
  - 首頁卡片顯示預估總額。改日期或換等級都會即時重算。

研究資料用 agent 補每日行程時，給它 `references/11-day-slots-brief.md`（推薦規則、名稱規則、連結檢查），並用 `scripts/check_trip_variant.py` 驗證。

# Trip data schema (v4) — shared by all research agents

All text fields are Traditional Chinese (Taiwan usage) and may contain markdown links `[名稱](https://…)`.
Status markers: ✅ 官網已確認｜🔸 非官方｜❓ 未能確認. Difficulty: 🔥🔴🟡🟢. Dates ISO `YYYY-MM-DD`.
Every date's weekday must be computed with Python. Every derived date (sale date, deadline) must give its rule
and source in `rule` ("出發前 115 天開賣（[Vy FAQ](url)）").

## variant_<ID>.json  (one per itinerary variant; written by variant agents)
{
  "id": "A",
  "title": "…",                 // card title, ≤ 10 字
  "tagline": "…",               // one line, what is special
  "fit": "…",                   // who it suits (in positive words, never "you can't have it all")
  "photo_hint": "…",            // English: what the card photo should show (e.g. "Geirangerfjord aerial")
  "places": { "<pid>": {"label":"克倫堡","orig":"Kronborg","query":"Kronborg, Helsingør","city":"<cid>","type":"世界遺產|城堡|峽灣|景點|健行","url":"official or europesolo link","note":"一句"} },
  "cities": { "<cid>": {"label":"哥本哈根","query":"København, Danmark","country":"丹麥"} },
  "directions": {
    "forward": DIRECTION,
    "reverse": DIRECTION
  },
  "daytrips": [ {"base":"<cid>","place":"<pid>","how":"…","note":"…","tour_kw":"Kronborg","tour_kw_zh":"克倫堡"} ],
  "operators": { "<oid>": {…same shape as shared.json…} },   // optional: local operators only this variant uses
  "corridors": [ {"name":"…","extra_days":"+1","highlights":"…","transport":"…"} ],
  "pitfalls": [ {"country":"挪威","item":"…","date":"…","fix":"…"} ],
  "passes": [ {"scope":"卑爾根","name":"[Bergen Card](url)","covers":"交通＋景點","fit":"…"} ]
}

DIRECTION = {
  "label": "哥本哈根進、維爾紐斯出",
  "start_date": "2027-07-14",            // leave Taiwan
  "end_date": "2027-08-15",              // back in Taiwan
  "summary": "1–3 sentences",
  "why_this_way": "what is better/cheaper/easier in this direction (flights, ferry timing, sale dates, festivals hit or missed)",
  "days": [                              // one entry per calendar day in Europe, arrival day to departure day
    {"date":"2027-07-15","base":"<cid>","sleep":"<cid>|night_ferry|night_train|plane",
     "places":["<pid>", …],              // places visited that day, in order (used by the day slider map)
     "fixed": true,                       // optional: a day the reader already has plans (business, wedding…) — no sights, never moved when dates change
     "text":"這天做什麼，一句",
     "slots": [ {"when":"上午|中午|下午|傍晚|晚上|全天","text":"…","places":["<pid>"],
                 "move": "day" | MOVE | null} ],   // "day" = this slot is the day's move; MOVE = local transport (bus to a trailhead, funicular…)
     "move": null | {"mode":"flight|train|scenic|bus|ferry|night_ferry|tour",   // scenic = transport that is itself the experience (Norway in a Nutshell, Flåm Railway, Bergen line…)
                     "from":"<cid>","to":"<cid>","operator":"<oid>","dep":"16:30","dur":"約 7 小時",
                     "status":"✅|🔸|❓","note":"…"}
    }
  ],
  "prep": [                              // 行程準備清單, sorted by date
    {"when":"現在|YYYY-MM-DD|出發前 2 個月","item":"…","difficulty":"🔥|🔴|🟡|🟢|—","planb":"…|—","rule":"how the date was derived, with source link, or ''"}
  ]
}

Operator ids (oid) used in `move.operator` — use these exact ids; add new ones only if needed and list them in your report:
dsb, vy, sj, vr, sj_norge, go_nordic, viking_line, tallink_silja, eckero, lux_express, flixbus, fjord_tours (Norway in a Nutshell), norled (Lysefjord boats), kolumbus, fjord1, sas, norwegian, airbaltic, finnair, elron, ltg_link, pv (Pasažieru vilciens), hsl, skyss, hurtigruten

## shared.json  (written by the shared research agent)
{
  "operators": { "<oid>": {"name":"Vy","url":"…","mode":"火車","stability":"穩定|普通|注意","punctuality":"…% (period, source link)","strikes":"recent strikes summary 2023–2026","note":"…"} },
  "festivals": [ {"city":"<cid>","name":"[名稱](url)","start":"2027-..","end":"2027-..","status":"✅|🔸|❓","impact":"房價/人潮/休館…"} ],
  "city_checks": { "<cid>": "已查，無 | short summary" },
  "tools": [ {"use":"行李寄放","site":"[…](…)","other":"…"} ],
  "passes": [ {"scope":"…","name":"[…](…)","covers":"…","price":"… 🔸 (date) or ❓","fit":"…"} ]
}

Place rules: `label` = established Traditional Chinese name, or the original name when there is none (never a literal
translation); `orig` = local/official name; `url` = official site in Chinese or English, "" when there is none (the
site falls back to Google Maps). Recommend sights that fit the traveller's interests; otherwise the city's most
popular sights (fixed default). Day `places` = all slot places in order.
