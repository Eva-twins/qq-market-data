import re, requests, datetime
urls = [l.strip() for l in open("scripts/ins_urls.txt", encoding="utf-8") if l.strip() and not l.startswith("#")]
out = []
H = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36", "Accept-Language": "zh-TW,zh;q=0.9"}
for u in urls:
    out.append("=" * 70); out.append(u)
    try:
        r = requests.get(u, headers=H, timeout=40)
        out.append(f"status={r.status_code} type={r.headers.get('content-type')} len={len(r.content)}")
        r.encoding = r.apparent_encoding if r.encoding in (None, "ISO-8859-1") else r.encoding
        t = r.text
        out.append(f"tr={len(re.findall(r'<tr', t, re.I))} table={len(re.findall(r'<table', t, re.I))} iframe={len(re.findall(r'<iframe', t, re.I))} script={len(re.findall(r'<script', t, re.I))}")
        for m in re.findall(r'<iframe[^>]+src=["\']([^"\']+)', t, re.I)[:5]: out.append("iframe src: " + m)
        for m in re.findall(r'(?:src|href)=["\']([^"\']+\.(?:js|json|htm|html|asp|aspx|php)[^"\']*)', t, re.I)[:25]: out.append("ref: " + m)
        txt = re.sub(r'<script.*?</script>|<style.*?</style>', '', t, flags=re.S | re.I)
        txt = re.sub(r'<[^>]+>', ' ', txt); txt = re.sub(r'\s+', ' ', txt)
        for m in re.findall(r'[^\n]{0,120}(?:iframe|sUrl|DJHTM)[^\n]{0,160}', t)[:15]: out.append("hint: " + m.strip())
        out.append("TEXT: " + txt[:2500])
        out.append("RAW HEAD: " + t[:1500].replace("\n", " "))
    except Exception as e:
        out.append("ERROR: " + repr(e))
open("logs/probe_ins.txt", "w", encoding="utf-8").write(f"# {datetime.datetime.utcnow().isoformat()}Z\n" + "\n".join(out))
print("\n".join(out)[:4000])
