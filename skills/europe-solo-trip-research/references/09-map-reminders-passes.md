# 路線圖、開賣提醒、通票參考

## 一、路線圖（放在結論裡）

**資料來源（固定）**
- 底圖：[Natural Earth](https://www.naturalearthdata.com/downloads/) 1:10m Admin-0 Countries（公共領域）。腳本第一次執行時從官方下載點下載並快取。
- 地點座標：OpenStreetMap 資料，用 OSM 官方的 Nominatim 查詢（等同在 [openstreetmap.org/export](https://www.openstreetmap.org/export) 看到的同一份資料）。每個點都記下 OSM 的 type/id，存在 `<圖檔>.points.json`，可以回頭查證。
- Nominatim 使用規定：每秒最多 1 次查詢、結果要快取（腳本已處理）。只送地名，不送任何使用者個資；User-Agent 用通用名稱。
- 圖下要有標示：「底圖：Natural Earth｜地點：© OpenStreetMap contributors（ODbL）｜路線為示意」，腳本已自動加上。

**做法**
1. 寫一個 trip.json（格式見 `scripts/route_map.py` 開頭說明）：
   - `stops`：基地，依行程順序，寫中文 `label`、給 Nominatim 的 `query`（用當地語言＋國家最準，例：`København, Danmark`）、`nights`。
   - `legs`：每段的交通工具 `train｜bus｜ferry｜night_ferry｜flight`。渡輪要加 `via` 海上轉折點（[經度, 緯度]），不然直線會畫過陸地。
   - `daytrips`：一日遊目的地與所屬基地（`base` 是 stops 的序號，從 0 開始）。
2. 執行：`python <skill>/scripts/route_map.py trip.json <輸出資料夾>/route_map.png`
3. **一定要打開圖片看一次**：地名互相蓋住就調 `offset`（基地用經緯度差，一日遊用點數），線畫過陸地就加 `via`，再重畫。
4. 放進回答：圖檔存在使用者看得到的資料夾（工作目錄或 scratchpad，給完整路徑），在結論用 `![路線圖](路徑)` 嵌入；在 Claude 桌面版另外用 SendUserFile（display: render）送出，確保看得到。圖下再寫一行文字版路線（`哥本哈根 ⛴ 奧斯陸 🚆 卑爾根 ✈ …`）。
5. Nominatim 查不到或找錯地方（例：同名小鎮）時，把 query 寫得更精確（加省份、國家），或直接給 `lat`/`lon`，並在 points.json 裡標 `manual`。

**無法執行 Python 或沒有網路時**：不要用別的來源硬畫，只放文字版路線，並說明「路線圖需要能執行腳本的環境」。

## 一之二、地點地圖（「實用工具」上面）

目的：使用者對某個地點有興趣時，點一下就能查位置、照片、營業時間、評論。

1. 寫 places.json（格式見 `scripts/places_map.py` 開頭）：正文提到的所有景點、一日遊目的地、順遊停靠點，每個寫中文 `label`、Nominatim 用的 `query`（當地語言＋城市）、`city`（所屬基地）、`type`（世界遺產／城堡／峽灣／景點…），有官網或本站連結就填 `url`。
2. 執行：`python <skill>/scripts/places_map.py places.json <輸出資料夾>`，會產生：
   - `places_table.md`：放進回答的表格，每個地名連到 Google 地圖搜尋（Google Maps URLs，不需要 API 金鑰，只帶地名）。
   - `places_map.html`：互動地圖（Leaflet＋OpenStreetMap 圖磚），點標記可開 Google 地圖或官網，任何瀏覽器都能開。
   - `places.kml`：使用者想要自己的 Google 地圖時，到 Google My Maps 匯入。不替使用者登入或建立 Google 地圖。
3. 檢查：打開 places_map.html（瀏覽器工具要用 http 伺服器開，file:// 只能看靜態快照），確認每個點都在對的城市附近；Nominatim 找錯同名地點就改 query 或給 lat/lon。
4. 交付：把 HTML 和 KML 放在使用者看得到的資料夾，在回答裡用相對或完整路徑嵌連結，並用 SendUserFile 送出。
5. **做成網站（環境有 Artifact 發佈工具時優先）**：Artifact 頁面不能載入外部地圖圖磚，所以用 `scripts/places_page.py` 另外產生一個自帶底圖的頁面：
   - `python <skill>/scripts/places_page.py places.json <資料夾>/<行程>_places.html`（places.json 可加 `name`（頁面名稱，2–4 個詞，例：「北歐波羅的海地點圖」）、`subtitle`，每個地點可加一行 `note`）。
   - 底圖是 Natural Earth 1:10m 國界簡化成 SVG，有經過的國家會上色；地點是 OSM 座標。頁面有城市按鈕（點了縮放到該城市）、拖曳與縮放、地點卡片（Google 地圖／官網連結）、依城市分組的地點索引，支援手機與深色模式。
   - 第一次發佈要加 `icon: "map"`；同一份行程更新時用同一個檔案路徑重新發佈，網址不變。
   - 發佈的頁面預設是**私人的**，只有使用者登入 claude.ai 後能開；要給旅伴看，請使用者從頁面的 Share 選單分享。不要替使用者改分享設定。
   - 回答裡把網址嵌在「📍 地點地圖」那行（例：`[互動地點地圖](artifact 網址)`），取代本機的 places_map.html 連結；地點表格照樣放。
   - 發佈前用本機瀏覽器檢查一次（http 伺服器開，不是 file://）：底圖有出現、每個點在對的城市、城市按鈕和卡片可以用。發佈後的私人頁面需要使用者登入，無法自動檢查，不要替使用者登入。

## 一之三、整份行程做成網站

> 有逐日行程時不要用這一節，改用 `references/10-trip-site.md` 的 `trip_site.py`（有每日滑桿地圖）。這一節只用在沒有逐日行程的回答（例如選目的地、單一主題整理）。

環境有 Artifact 發佈工具時，聊天裡的答案交出後，再把整份答案做成一個網頁：
1. 把聊天裡的答案原文存成 plan.md（同一份，不要另外改寫）。
2. places.json 加 `name`（頁面名稱，例：「北歐波羅的海獨旅計畫」）與 `subtitle`（天數、進出城市、示意日期、查證日期）。
3. 執行：`python <skill>/scripts/plan_site.py plan.md places.json <資料夾>/<行程>_plan.html <路線圖.png>`
   - 每個 `##` 段落變成一節，上方有可點的段落目錄；表格可以左右捲動；路線圖直接嵌進頁面；「📍 地點地圖」那節換成互動地圖（城市縮放、地點卡片、Google 地圖／官網連結）。
   - 本機檔案連結（例：places.kml）在網頁上只留文字；KML 和 .ics 仍用 SendUserFile 給使用者。
4. 用本機 http 伺服器開一次檢查：段落數、表格、地圖點數、沒有橫向捲動。
5. 發佈：第一次加 `icon: "map"`，之後同一個檔案路徑重新發佈（網址不變）。頁面預設私人，要給旅伴看由使用者從 Share 選單分享。
6. 回答最後加一行：`🌐 [整份行程網頁](網址)（私人頁面，分享請用頁面上的 Share）`。

## 二、開賣前一天提醒（回答最後詢問）

- 對象：先訂清單裡「還沒開賣」或「班表還沒公布」的每一項，各一個提醒，所以會依開賣日分成好幾個階段。
- 日期：
  - 官網有公布開賣日 → 用公布的日期。
  - 官網只有規則（例：Vy「出發前 115 天開賣」）→ 依核心原則 10 推算，標 `"estimated": true`，提醒標題會加「（推算）」。
  - 連規則都沒有（例：「2027 年班表一公布」）→ 設一個「去看是否公布」的檢查日（例：往年公布月份的月初），標推算，描述寫明依據。
- 提醒時間：開賣日的**前一天** 09:00（台灣時間，可依使用者時區改 `remind_at`／`tz`）。
- 做法：使用者選「要」之後，寫 reminders.json（格式見 `scripts/reminders_ics.py` 開頭），執行 `python <skill>/scripts/reminders_ics.py reminders.json <資料夾>/trip_reminders.ics`，把檔案交給使用者（SendUserFile），說明可以匯入 Google 日曆、Apple 行事曆、Outlook，並列出每個提醒的日期與項目（表格）。
- 不替使用者登入日曆或建立帳號；也不用排程工具代替使用者「自動搶票」。
- 環境裡有使用者自己的日曆工具（例如已連接的行事曆）時，可以改問「要直接加進你的日曆嗎？」，使用者同意才建立。

## 三、通票參考（實用工具下面）

- 範圍：本次行程經過的每個**城市**（城市卡、市內交通多日票）、**區域**（例：Fjord/挪威縮影套票、瑞士區域通票）、**國家**（國鐵通票、博物館卡），以及跨國（Interrail／Eurail）。
- 每列寫：範圍｜通票名稱（嵌本站或官網連結）｜含交通／景點／兩者｜一句話判斷適不適合這份行程（例：「克倫堡不含，要算 3 個以上景點才划算」）。
- 價格只在確認過時寫，標查證日期；不確定寫 ❓。整段標題寫「僅供參考，購買前請看官網」。
- 踩點派（確認問題第 5 題 A／B）要在規劃時就算通票划不划算，結果寫進先訂清單；漫遊派只列參考表。
