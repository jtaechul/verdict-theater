#!/usr/bin/env python3
"""공공기관 규정(학칙·공단·공공기관) 웹 검색 → 목록·본문 수집 (0원)."""
import json, os, re, sys, time, urllib.parse, urllib.request
OUT = sys.argv[1]; os.makedirs(OUT + "/pub", exist_ok=True)
B = "https://www.law.go.kr/LSW/"
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36", "Accept-Language": "ko-KR", "Referer": B + "schlPubRulSc.do"}
def get(url, data=None):
    time.sleep(1.0)
    try:
        r = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode() if data else None, headers=H)
        with urllib.request.urlopen(r, timeout=40) as resp: return resp.read().decode("utf8", "ignore")
    except Exception as e: return "ERR " + str(e)
def txt(s):
    s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s); s = re.sub(r"<br\s*/?>|</p>|</div>|</li>|</tr>", "\n", s); s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"&nbsp;", " ", s); s = re.sub(r"[ \t]+", " ", s); return re.sub(r"\n\s*\n+", "\n", s).strip()
rows = {}
probe = {}
for sec in ["schlPubRulNm", "bdyText"]:
    for q in ["직무발명", "지식재산", "발명", "특허", "산업재산"]:
        for pg in range(1, 8):
            p = {"menuId": 11, "subMenuId": 59, "tabMenuId": 287, "section": sec, "query": q, "outmax": 50, "pg": pg, "nwYn": "Y", "selSort": "10asc"}
            s = get(B + "schlPubRulSc.do?" + urllib.parse.urlencode(p))
            if pg == 1: open(f"{OUT}/pub/sc_{sec}_{q}.html", "w").write(s)
            found = re.findall(r"[a-zA-Z]+\(\s*'(\d{4,})'[^)]*\)[^>]*>(.*?)</a>", s, re.S)
            cnt = re.search(r'Cnt">\s*([\d,]+)', s)
            probe[f"{sec}|{q}|{pg}"] = {"n": len(found), "tot": cnt.group(1) if cnt else None}
            new = 0
            for seq, nm in found:
                nm = txt(nm)
                if seq not in rows and nm: rows[seq] = nm; new += 1
            if not found or new == 0: break
json.dump({"probe": probe, "rows": rows}, open(f"{OUT}/pub/list.json", "w"), ensure_ascii=False, indent=1)
print("rows", len(rows)); [print(k, v) for k, v in list(rows.items())[:400]]
# 본문: 엔드포인트 후보 시도
KEY = re.compile(r"발명|지식재산|특허|산업재산")
eps = ["schlPubRulInfoP.do?schlPubRulSeq={}", "schlPubRulInfoR.do?schlPubRulSeq={}", "schlPubRulInfo.do?schlPubRulSeq={}"]
good = None; bodies = {}
for seq, nm in rows.items():
    if not KEY.search(nm): continue
    for ep in ([good] if good else eps):
        s = get(B + ep.format(seq)); t = txt(s)
        if len(t) > 1500 and ("제1조" in t or "목적" in t):
            good = ep; bodies[seq] = {"name": nm, "text": t[:120000]}; break
    if len(bodies) >= 120: break
json.dump({"ep": good, "bodies": bodies}, open(f"{OUT}/pub/bodies.json", "w"), ensure_ascii=False)
print("endpoint", good, "bodies", len(bodies))
