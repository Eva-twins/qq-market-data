"""只探測、不解析：保發中心樞紐 XLS 是否有『公司別』欄位；FYPE 速報的險別。結果寫入 data/probe_tii.json"""
import requests, json, re, io, os, subprocess, tempfile, datetime
import xlrd
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}
out = {"when": datetime.datetime.utcnow().isoformat(), "xls": [], "index": {}, "fype": []}
NAMES = ["xPivoMonInvPrm1", "xPivoMonInvBif1", "xPivoMonInvClm1", "xPivoMonInvNew1", "xPivoMonInvNew2", "xPivoMonInvPrm2", "xPivoMonInvBif2", "xPivoMonInvClm2", "xPivoMonPrm1", "xPivoMonClm1"]
for n in NAMES:
    o = {"name": n}
    try:
        r = requests.get(f"https://pivot.tii.org.tw/lifesta/{n}.xls", headers=UA, timeout=90)
        o["status"] = r.status_code; o["size"] = len(r.content)
        if r.status_code == 200:
            s = xlrd.open_workbook(file_contents=r.content).sheet_by_index(0)
            o["shape"] = [s.nrows, s.ncols]
            o["head"] = [[str(c)[:18] for c in s.row_values(i)[:24]] for i in range(min(10, s.nrows))]
            o["last"] = [[str(c)[:18] for c in s.row_values(i)[:24]] for i in range(max(0, s.nrows - 2), s.nrows)]
            txt = " ".join(str(c) for i in range(s.nrows) for c in s.row_values(i))
            o["company_hits"] = sorted(set(re.findall(r"[\u4e00-\u9fa5]{2,5}人壽", txt)))[:40]
    except Exception as e:
        o["error"] = f"{type(e).__name__}: {str(e)[:200]}"
    out["xls"].append(o)
for u in ["https://www.tii.org.tw/tii/actuarial/actuarial3/pivot/index.html", "https://insdb.tii.org.tw/pivot/index.asp?module=introDB&files=introDB4"]:
    o = {}
    try:
        r = requests.get(u, headers=UA, timeout=60); o["status"] = r.status_code
        o["links"] = sorted(set(re.findall(r'href=["\']([^"\']+\.(?:xls|xlsx|pdf)[^"\']*)', r.text)))[:80]
        o["text"] = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", r.text))[:1500]
    except Exception as e:
        o["error"] = f"{type(e).__name__}: {str(e)[:200]}"
    out["index"][u] = o
today = datetime.date.today()
for k in range(1, 5):
    d = (today.replace(day=1) - datetime.timedelta(days=30 * k)); ym = d.strftime("%Y%m")
    for u in [f"https://www.tii.org.tw/export/sites/tii/actuarial/files/FYPE_Report_{ym}.pdf", f"https://www.tii.org.tw/export/sites/tii/actuarial/files/FYPE_Report{ym}.pdf"]:
        o = {"url": u}
        try:
            r = requests.get(u, headers=UA, timeout=60); o["status"] = r.status_code; o["size"] = len(r.content)
            if r.content[:5] == b"%PDF-":
                with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f: f.write(r.content); p = f.name
                tx = subprocess.run(["pdftotext", "-layout", p, "-"], capture_output=True, text=True, timeout=60).stdout; os.unlink(p)
                o["text_len"] = len(tx); o["head"] = tx[:1800]
        except Exception as e:
            o["error"] = f"{type(e).__name__}: {str(e)[:200]}"
        out["fype"].append(o)
os.makedirs("data", exist_ok=True)
json.dump(out, open("data/probe_tii.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("done")
