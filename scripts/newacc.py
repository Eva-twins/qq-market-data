#!/usr/bin/env python3
"""每日抓精財網「類全委商品總覽」全部清單（約 600+ 檔，依發行日期由新到舊），
記錄每檔第一次被看到的日期，輸出 data/newacc.json 供平台「新帳戶動態」自動顯示。
解析失敗或筆數異常時不覆蓋舊檔，只寫 logs/newacc.log。"""
import json, os, re, sys, datetime
import requests
from bs4 import BeautifulSoup

URL = "https://www.sharpinvest.com/Product/OverView"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
      "Accept-Language": "zh-TW,zh;q=0.9"}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "newacc.json")
LOG = os.path.join(ROOT, "logs", "newacc.log")
TZ = datetime.timezone(datetime.timedelta(hours=8))
NOW = datetime.datetime.now(TZ)
TODAY = NOW.strftime("%Y-%m-%d")
DATE = re.compile(r"(20\d{2})[-/.](\d{1,2})[-/.](\d{1,2})")

def log(*a):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    s = " ".join(str(x) for x in a)
    print(s)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(s + "\n")

def parse(html):
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for tr in soup.find_all("tr"):
        tds = [re.sub(r"\s+", " ", td.get_text(" ", strip=True)) for td in tr.find_all(["td", "th"])]
        if len(tds) < 4:
            continue
        m = DATE.search(tds[-1]) or next((DATE.search(t) for t in tds if DATE.search(t)), None)
        if not m or "人壽" not in " ".join(tds[:3]) and "委託" not in tds[0]:
            continue
        if tds[0].startswith("類全委帳戶名稱") or len(tds[0]) > 120 or not tds[1].endswith("人壽"):
            continue
        d = f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
        rows.append({"n": tds[0], "i": tds[1], "h": tds[2], "d": d})
    return rows

def main():
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    open(LOG, "w").close()
    r = requests.get(URL, headers=UA, timeout=90)
    log("HTTP", r.status_code, "bytes", len(r.content), "enc", r.encoding)
    r.encoding = r.apparent_encoding if not r.encoding or r.encoding.lower() == "iso-8859-1" else r.encoding
    html = r.text
    m = re.search(r"總共發行\s*(\d+)\s*檔", BeautifulSoup(html, "html.parser").get_text(" ", strip=True))
    total = int(m.group(1)) if m else None
    log("頁面宣稱總檔數:", total, "| tr:", html.count("<tr"), "| 前 300 字:", re.sub(r"\s+", " ", BeautifulSoup(html, "html.parser").get_text(" ", strip=True))[:300])
    rows = parse(html)
    log("解析出", len(rows), "檔")
    for x in rows[:5]:
        log("  ", x)
    if not rows or (total and len(rows) < total * 0.9):
        log("筆數不足，不更新 data/newacc.json（保留舊檔）")
        sys.exit(0 if os.path.exists(OUT) else 1)
    old = {}
    if os.path.exists(OUT):
        o = json.load(open(OUT, encoding="utf-8"))
        old = {x["k"]: x["fs"] for x in o.get("rows", [])}
    first = not old
    out = []
    for x in rows:
        k = f"{x['n']}|{x['d']}"
        out.append({**x, "k": k, "fs": old.get(k, x["d"] if first else TODAY)})
    out.sort(key=lambda x: (x["d"], x["fs"]), reverse=True)
    new = [x["k"] for x in out if x["fs"] == TODAY and not first]
    # 只保留發行日在近 400 天內與未來的明細，其餘只留總數
    cut = (NOW - datetime.timedelta(days=400)).strftime("%Y-%m-%d")
    keep = [x for x in out if x["d"] >= cut]
    # 已消失的舊項目（日期被改或下架）也記一下
    gone = [k for k in old if k not in {x["k"] for x in out}][:20]
    obj = {"updated": NOW.strftime("%Y-%m-%d %H:%M"), "total": total or len(rows), "parsed": len(rows),
           "new": new, "gone": gone, "rows": keep}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(obj, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    log("寫入", len(keep), "檔明細；今日新增", len(new), "；消失/變動", len(gone))

if __name__ == "__main__":
    main()
