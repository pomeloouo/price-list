"""抓取來源訂購單，只輸出 分類 / 品名 / 價格 到 data.json。
來源網址從環境變數 SOURCE_URL 讀取（GitHub Secret），程式碼內不含任何來源資訊。
"""
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timezone, timedelta
from html.parser import HTMLParser

MIN_ITEMS = 200          # 少於這個數量視為抓取失敗，不覆蓋舊資料
OUT = os.path.join(os.path.dirname(__file__), "..", "data.json")

# 加價設定（GitHub Variables，可不設）：MARKUP_PCT=10 代表 +10%，MARKUP_ADD=50 代表每項 +50 元
MARKUP_PCT = float(os.environ.get("MARKUP_PCT") or 0)
MARKUP_ADD = float(os.environ.get("MARKUP_ADD") or 0)
ROUND_TO = int(os.environ.get("ROUND_TO") or 1)  # 進位到 1/5/10 元

ITEM_RE = re.compile(r"^(.*?)\s*-\s*\$\s*([\d,]+)\s*$")
CAT_RE = re.compile(r"^\s*\d+\.\s*(.*?)\s*--\s*共計\s*\d+\s*樣.*$")


class SelectParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_select = False
        self.in_option = False
        self.buf = ""
        self.groups = []  # list of list[str]

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "select" and a.get("name") == "product[]":
            self.in_select = True
            self.groups.append([])
        elif tag == "option" and self.in_select:
            if self.in_option:  # 沒有 </option> 的寫法
                self.groups[-1].append(self.buf.strip())
            self.in_option = True
            self.buf = ""

    def handle_endtag(self, tag):
        if tag == "option" and self.in_option:
            self.groups[-1].append(self.buf.strip())
            self.in_option = False
        elif tag == "select" and self.in_select:
            if self.in_option:
                self.groups[-1].append(self.buf.strip())
                self.in_option = False
            self.in_select = False

    def handle_data(self, data):
        if self.in_option:
            self.buf += data


def price_out(p):
    v = p * (1 + MARKUP_PCT / 100) + MARKUP_ADD
    if ROUND_TO > 1:
        return int(-(-v // ROUND_TO) * ROUND_TO)  # 無條件進位
    return int(round(v))


def main():
    url = os.environ.get("SOURCE_URL")
    if not url:
        sys.exit("缺少 SOURCE_URL")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            html = r.read().decode("utf-8", errors="replace")
    except Exception as e:
        sys.exit(f"來源連線失敗（{type(e).__name__}），保留舊資料")

    p = SelectParser()
    p.feed(html)

    cats, total = [], 0
    for opts in p.groups:
        if not opts:
            continue
        m = CAT_RE.match(opts[0])
        name = m.group(1) if m else opts[0]
        items = []
        for t in opts[1:]:
            im = ITEM_RE.match(t)
            if not im or not im.group(1).strip():
                continue  # 空品名或格式不符的列跳過
            items.append({"n": im.group(1).strip(),
                          "p": price_out(int(im.group(2).replace(",", "")))})
        if items:
            cats.append({"c": name, "items": items})
            total += len(items)

    if total < MIN_ITEMS:
        sys.exit(f"只解析到 {total} 筆，疑似來源異常或改版，保留舊資料")

    # 商品內容沒變就不改檔，避免每次都產生 commit
    try:
        with open(OUT, encoding="utf-8") as f:
            if json.load(f).get("categories") == cats:
                print(f"無變動（{total} 筆）")
                return
    except (FileNotFoundError, ValueError):
        pass

    tw = timezone(timedelta(hours=8))
    data = {"updated": datetime.now(tw).strftime("%Y-%m-%d %H:%M"),
            "count": total, "categories": cats}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print(f"OK {len(cats)} 分類 / {total} 筆")


if __name__ == "__main__":
    main()
