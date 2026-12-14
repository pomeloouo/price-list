# 商品價目表（GitHub Pages 靜態站）

每天 06:17、18:17（台灣時間）由 GitHub Actions 自動抓取上游價目，加價後寫入 `data.json`，前端只讀 `data.json`。
來源網址存放在 GitHub Secret，不會出現在程式碼、網頁或 data.json 中。

## 部署步驟

1. GitHub 新建 repo（public 即可），上傳本資料夾全部檔案（含 `.github` 隱藏資料夾）。
2. **Settings → Secrets and variables → Actions → Secrets → New repository secret**
   - Name：`SOURCE_URL`
   - Value：上游訂購單網址
3. **同頁 Variables 分頁 → New repository variable**（加價設定，不需要的可不建）
   | 名稱 | 範例 | 說明 |
   |---|---|---|
   | `MARKUP_PCT` | `8` | 加價百分比（+8%） |
   | `MARKUP_ADD` | `50` | 每項固定加價（+50 元），與百分比可同時用：先乘再加 |
   | `ROUND_TO` | `10` | 無條件進位到 10 元（1 = 不進位） |
4. **Settings → Actions → General → Workflow permissions** 選 **Read and write permissions** → Save。
5. **Actions 分頁 → 更新商品資料 → Run workflow** 手動跑第一次，綠勾後 repo 會出現 `data.json`。
6. **Settings → Pages → Source：Deploy from a branch → main / (root)** → Save，約 1 分鐘後拿到網址。

## 自訂

- 店名、估價單附加的聯絡方式：改 `index.html` 最上方 `SITE_NAME`、`CONTACT`。
- 更新頻率：改 `.github/workflows/update.yml` 的 cron（UTC 時間）。

## 異常時的行為

- 上游連不上、或解析不到 200 筆（改版／當機）→ workflow 失敗（GitHub 寄信通知），`data.json` 保留上一版，網站照常顯示。
- 商品內容沒變 → 不 commit。
- 注意：GitHub 會在 repo 60 天沒有活動時自動停用排程。只要價格有變動就會有 commit，正常不會觸發；若被停用，到 Actions 分頁按 Enable 即可。
