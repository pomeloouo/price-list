"""抓原價屋線上估價頁（公開頁面），輸出 coolpc.json 供後台比價用。
格式：{"updated","count","groups":[{"c":大類,"items":[{"n","s":子分類,"p":現價,"o":異動前價格(可無),"g":[贈品/活動說明],"gv":贈品價值合計}]}]}
"""
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timezone, timedelta
from html.parser import HTMLParser

URL = "https://www.coolpc.com.tw/evaluate.php"
OUT = os.path.join(os.path.dirname(__file__), "..", "coolpc.json")
MIN_ITEMS = 2000  # 正常約 6000+ 筆，太少視為改版或被擋

PRICE_RE = re.compile(r"^(.*?),\s*\$(\d+)(?:\s*([↘↗])\s*\$(\d+))?(.*)$")
GIFT_RE = re.compile(r"送|贈")
GIFT_VAL_RE = re.compile(r"(?:牌價|價值|市價)\s*\$?\s*([\d,]+)")


class P(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.groups = []          # [{"c", "items"}]
        self.label = ""           # 目前這一列的大類名稱
        self.in_t = False         # 在 <td class=t> 內
        self.sel = None           # 目前 select 對應的 group
        self.sub = ""             # optgroup label
        self.opt = None           # 目前 option 的 attrs
        self.buf = ""

    def flush(self):
        if self.opt is None or self.sel is None:
            self.opt = None
            return
        txt = re.sub(r"\s+", " ", self.buf).strip()
        a, self.opt, self.buf = self.opt, None, ""
        if not txt or a.get("value") in (None, "0"):
            return
        items = self.sel["items"]
        if "disabled" in a:
            body = txt.lstrip("↪ ").strip()
            if txt.startswith("↪"):
                if items and items[-1]["s"] == self.sub:
                    it = items[-1]
                    if GIFT_RE.search(body):
                        it.setdefault("g", []).append(body)
                        m = GIFT_VAL_RE.search(body)
                        if m:
                            it["gv"] = it.get("gv", 0) + int(m.group(1).replace(",", ""))
            return
        m = PRICE_RE.match(txt)
        if not m:
            return
        name, p1, arrow, p2, _tail = m.groups()
        it = {"n": name.strip(), "s": self.sub, "p": int(p1)}
        if arrow:  # $舊↘$新 或 $舊↗$新
            it["p"], it["o"] = int(p2), int(p1)
        items.append(it)

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v if v is not None else "") for k, v in attrs}
        if tag == "td":
            self.in_t = a.get("class") == "t"
            if self.in_t:
                self.label = ""
        elif tag == "a":
            self.in_t = False
        elif tag == "select":
            self.flush()
            if re.fullmatch(r"n\d+", a.get("name", "")):
                self.sel = {"c": self.label.strip(), "items": []}
                self.groups.append(self.sel)
                self.sub = ""
            else:
                self.sel = None
        elif tag == "optgroup":
            self.flush()
            self.sub = a.get("label", "").strip()
        elif tag == "option":
            self.flush()
            if self.sel is not None:
                self.opt = a
                self.buf = ""

    def handle_endtag(self, tag):
        if tag == "option":
            self.flush()
        elif tag == "select":
            self.flush()
            self.sel = None
        elif tag == "td":
            self.in_t = False

    def handle_data(self, data):
        if self.in_t:
            self.label += data
        if self.opt is not None:
            self.buf += data


def parse(html):
    p = P()
    p.feed(html)
    p.flush()
    return [g for g in p.groups if g["items"]]


def main():
    if len(sys.argv) > 1:  # 本機測試：python fetch_coolpc.py 存好的頁面.html
        raw = open(sys.argv[1], "rb").read()
    else:
        req = urllib.request.Request(URL, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
            "Accept-Language": "zh-TW,zh;q=0.9"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read()
        except Exception as e:
            sys.exit(f"原價屋連線失敗（{type(e).__name__}），保留舊資料")
    html = raw.decode("big5hkscs", errors="replace")
    groups = parse(html)
    total = sum(len(g["items"]) for g in groups)
    if total < MIN_ITEMS and len(sys.argv) == 1:
        sys.exit(f"原價屋只解析到 {total} 筆，疑似改版或被擋，保留舊資料")

    try:
        with open(OUT, encoding="utf-8") as f:
            if json.load(f).get("groups") == groups:
                print(f"原價屋無變動（{total} 筆）")
                return
    except (FileNotFoundError, ValueError):
        pass
    tw = timezone(timedelta(hours=8))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"updated": datetime.now(tw).strftime("%Y-%m-%d %H:%M"),
                   "count": total, "groups": groups}, f, ensure_ascii=False, separators=(",", ":"))
    print(f"原價屋 OK {len(groups)} 大類 / {total} 筆")


if __name__ == "__main__":
    main()
