#!/usr/bin/env python3
import json, os, re, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
OC = os.environ.get("LAW_OC") or "panryetheater"
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
BODY = "https://www.law.go.kr/DRF/lawService.do"
LIST = "https://www.law.go.kr/DRF/lawSearch.do"
def get(base, p):
    url = base + "?" + urllib.parse.urlencode(dict(p, OC=OC))
    for i in range(4):
        time.sleep(1.2)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "verdict-theater/1.0"}), timeout=40) as r: return r.read()
        except Exception as e: print("retry", e); time.sleep(3)
    return b""
def tx(el): return (el.text or "") if el is not None else ""
def clean(s):
    s = re.sub(r"<br\s*/?>", "\n", s or ""); s = re.sub(r"<[^>]+>", "", s); return re.sub(r"\n{3,}", "\n\n", s).strip()
res = {"prec": {}, "law": {}, "expc_try": {}}
for pid in ["157644", "184234", "327668", "417958", "418106", "332880", "326048"]:
    raw = get(BODY, {"target": "prec", "type": "XML", "ID": pid})
    try:
        root = ET.fromstring(raw)
        res["prec"][pid] = {k: clean(tx(root.find(k))) for k in ("사건명", "사건번호", "선고일자", "법원명", "판시사항", "판결요지", "판례내용")}
    except Exception as e: res["prec"][pid] = {"error": str(e)}
# 기술이전법 시행령 — 공공연구기관 범위 조문 찾기
raw = get(LIST, {"target": "law", "type": "XML", "query": "기술의 이전 및 사업화 촉진에 관한 법률 시행령", "display": 5})
mst = ""
for l in ET.fromstring(raw).findall("law"):
    if tx(l.find("법령명한글")).strip() == "기술의 이전 및 사업화 촉진에 관한 법률 시행령": mst = tx(l.find("법령일련번호")); break
raw = get(BODY, {"target": "law", "type": "XML", "MST": mst})
root = ET.fromstring(raw)
for u in root.iter("조문단위"):
    if tx(u.find("조문여부")) != "조문": continue
    head = tx(u.find("조문내용"))
    if "공공연구기관" in head or tx(u.find("조문번호")) in ("3", "4"):
        parts = [head]
        for h in u.iter("항"):
            parts.append(tx(h.find("항내용")))
            for ho in h.iter("호"):
                parts.append("  " + tx(ho.find("호내용")))
                for m in ho.iter("목"): parts.append("    " + tx(m.find("목내용")))
        res["law"][tx(u.find("조문번호")) + "-" + tx(u.find("조문가지번호"))] = clean("\n".join(p for p in parts if p))
# 해석례 목록 — 다른 파라미터로 시도
for q in ["직무발명", "기술료"]:
    for t in ["expc"]:
        raw = get(LIST, {"target": t, "type": "XML", "query": q, "display": 50})
        res["expc_try"][q] = raw[:3000].decode("utf8", "ignore")
json.dump(res, open(os.path.join(OUT, "result2.json"), "w"), ensure_ascii=False, indent=1)
print("done", list(res["prec"]), list(res["law"]))
