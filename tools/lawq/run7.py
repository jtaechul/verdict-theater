#!/usr/bin/env python3
"""학칙·공단·공공기관 규정 API/웹 경로 탐색 (값 0원)."""
import json, os, re, sys, time, urllib.parse, urllib.request
OC = os.environ.get("LAW_OC") or "panryetheater"
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
def get(url, data=None):
    time.sleep(1.2)
    h = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36", "Accept-Language": "ko-KR"}
    try:
        r = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode() if data else None, headers=h)
        with urllib.request.urlopen(r, timeout=40) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:
        return 0, str(e).encode()
def text(b):
    s = b.decode("utf8", "ignore"); s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s); s = re.sub(r"<[^>]+>", " ", s); return re.sub(r"\s+", " ", s).strip()
rep = {}
for tg in ["school", "public", "pi", "ppm", "schlPubRul", "pubRul", "insttRul", "ppl"]:
    for knd in ["", "1", "2", "3"]:
        p = {"OC": OC, "target": tg, "type": "XML", "query": "직무발명", "display": 100}
        if knd: p["knd"] = knd
        st, b = get("https://www.law.go.kr/DRF/lawSearch.do?" + urllib.parse.urlencode(p))
        rep[f"drf|{tg}|{knd}"] = {"st": st, "len": len(b), "head": b[:300].decode("utf8", "ignore"), "text": text(b)[:200]}
        if b"<?xml" not in b[:50]:
            break
for u in ["https://www.law.go.kr/LSW/schlPubRulSc.do?query=%EC%A7%81%EB%AC%B4%EB%B0%9C%EB%AA%85",
          "https://www.law.go.kr/LSW/schlPubRulSc.do?menuId=11&subMenuId=59&tabMenuId=287&query=%EC%A7%81%EB%AC%B4%EB%B0%9C%EB%AA%85"]:
    st, b = get(u); open(os.path.join(OUT, "schl_web.html"), "wb").write(b)
    rep["web|" + u[-40:]] = {"st": st, "len": len(b), "text": text(b)[:400], "seqs": re.findall(r"(?:schlPubRulSeq|pubRulSeq|lsiSeq)[=\"':,\s(]+(\d+)", b.decode("utf8", "ignore"))[:20]}
json.dump(rep, open(os.path.join(OUT, "schl_probe.json"), "w"), ensure_ascii=False, indent=1)
for k, v in rep.items():
    print(k, v["st"], v["len"], (v.get("head") or v.get("text"))[:160].replace("\n", " "))
