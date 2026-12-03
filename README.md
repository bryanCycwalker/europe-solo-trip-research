# 歐洲獨旅規劃 Skill（Europe Solo Trip Research）

讓 Claude 依照 [Europe Solo 歐洲獨旅](https://europesolo.com) 的規劃方法，幫你查資料、排行程：

- **四維度選目的地**：目的地、通票與預算、方便性、精力。
- **防後悔訂票漏斗**：以最難搶的景點排骨架 → 機票與難買的長途交通 → 住宿（由近到遠）→ 一日遊填空 → 總體檢，一律以官網查證。
- **每個推薦都附 Plan B**，並標出查證日期與狀態（✅ 官網已確認｜🔸 非官方｜❓ 未能確認）。
- **每份逐日行程都附互動網站**：每日滑桿地圖（滑到哪天就看那天上午／下午／晚上）、行程骨架、交通穩定度、預算估算。日期可前後挪動，網頁會自動重排；中間有固定行程（例如商務）的日子不會被移動。
- **先給一個推薦版本**，其他方案列成比較表，說「展開 B」才排完整並加進同一個網站。
- **還在猶豫 A 或 B 時**（例如「北越還是中越」），每個選項都排完整，用對照表比較並給推薦，全部放進同一個網站。
- **可以產生提醒檔**：各票種的開賣日 `.ics` 提醒。

作者：[Europe Solo 歐洲獨旅](https://europesolo.com)

## 安裝（Claude Code）

在 Claude Code 裡輸入：

```
/plugin marketplace add bryanCycwalker/europe-solo-trip-research
/plugin install europe-solo-trip-research@europesolo
```

用 Claude 桌面 App 的 Code 分頁時，也可以按輸入框旁的 **+** → 外掛（Plugins），用介面加入。

安裝後直接說出需求就會啟用，也可以輸入 `/europe-solo-trip-research:europe-solo-trip-research` 手動叫出。例如：

> 明年暑假有一個月，想去北歐和波羅的海三國，特別想看世界遺產、峽灣和城堡。

Claude 會先問幾個確認問題（日期、人數、想看什麼、預算等）。不想回答可以說「直接排」，它會用預設值。

### 更新

```
/plugin marketplace update europesolo
```

或在 `/plugin` → Marketplaces 開啟自動更新。

## 需要的環境

- **[Claude Code](https://code.claude.com)**：建議使用。產生地圖、網站、提醒檔的腳本需要能連外網。
- **Python 3.10 以上**，再安裝套件：`pip install -r requirements.txt`
- 只要文字版規劃，不需要 Python。

### 會連到的外部服務

| 服務 | 用途 | 送出什麼 |
|---|---|---|
| OpenStreetMap Nominatim | 查地點座標 | 只送地名；每秒最多 1 次，結果快取在 `~/.cache/europe-solo-trip-research` |
| Natural Earth | 國界底圖（公共領域） | 只下載一次 |
| Wikimedia Commons | 路線卡片照片（CC 授權，網站頁尾標示作者） | 只送搜尋關鍵字 |

腳本不會送出任何個人資料。User-Agent 是 `europe-solo-trip-research-skill/1.0 (+https://europesolo.com)`。

## 它不會做的事

- 不會替你訂票、付款、登入或填個資。它只負責查證與排草稿，下單由你自己來。
- 營業時間、票價、班次以官網為準。回答裡的資料都附查證日期，出發前請再確認一次。

## 問題回報

發現連結失效、資料過期，或行程排得不合理，請到 [Issues](../../issues) 用「資料錯誤回報」範本回報。
附上城市、項目、你看到的正確資訊和來源連結，修正會最快。

## 版本紀錄

見 [CHANGELOG.md](CHANGELOG.md)。
