#!/usr/bin/env python3
"""법제처 OPEN API 조회 — 직무발명 보상 검토용 (값 0원 · 공개 API)."""
import json, os, re, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
OC = os.environ.get("LAW_OC") or "panryetheater"
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
LIST = "https://www.law.go.kr/DRF/lawSearch.do"
BODY = "https://www.law.go.kr/DRF/lawService.do"
_last = [0.0]
def get(base, p):
    p = dict(p, OC=OC)
    url = base + "?" + urllib.parse.urlencode(p)
    for i in range(4):
        g = time.monotonic() - _last[0]
        if g < 1.2: time.sleep(1.2 - g)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "verdict-theater/1.0"}), timeout=40) as r:
                _last[0] = time.monotonic(); return r.read()
        except Exception as e:
            _last[0] = time.monotonic(); print("retry", e); time.sleep([2,5,12,0][i])
    return b""
def tx(el): return (el.text or "") if el is not None else ""
def clean(s):
    s = re.sub(r"<br\s*/?>", "\n", s or ""); s = re.sub(r"<[^>]+>", "", s); return re.sub(r"\n{3,}", "\n\n", s).strip()
res = {"prec_lists": {}, "prec": {}, "expc_lists": {}, "expc": {}, "law": {}}
# 1) 판례 목록
for q, scope in [("직무발명보상금", 1), ("직무발명 보상금 실시료 수입", 2), ("독점권 기여율", 2), ("무상의 통상실시권 직무발명 보상", 2), ("직무발명 보상규정 불이익 변경", 2)]:
    raw = get(LIST, {"target": "prec", "type": "XML", "query": q, "display": 100, "search": scope})
    rows = []
    try:
        root = ET.fromstring(raw)
        for p in root.findall("prec"):
            rows.append({k: tx(p.find(k)) for k in ("판례일련번호", "사건명", "사건번호", "선고일자", "법원명")})
        res["prec_lists"][q] = {"total": tx(root.find("totalCnt")), "rows": rows}
    except Exception as e:
        res["prec_lists"][q] = {"error": str(e), "raw": raw[:300].decode("utf8", "ignore")}
# 2) 핵심 판례 본문 — 사건번호로 고른다
WANT = ["2023다237514", "2009다75178", "2017다289903", "2021다258463", "2025다219742", "2025다217407", "2011다77313", "2018다287362", "2013다47439"]
seen = {}
for q in res["prec_lists"].values():
    for r in q.get("rows", []):
        no = r["사건번호"].replace(" ", "")
        for w in WANT:
            if w in no and w not in seen:
                seen[w] = r["판례일련번호"]
for w in WANT:
    if w not in seen:
        raw = get(LIST, {"target": "prec", "type": "XML", "query": w, "display": 5})
        try:
            for p in ET.fromstring(raw).findall("prec"):
                if w in tx(p.find("사건번호")).replace(" ", ""):
                    seen[w] = tx(p.find("판례일련번호")); break
        except Exception: pass
for w, pid in seen.items():
    raw = get(BODY, {"target": "prec", "type": "XML", "ID": pid})
    try:
        root = ET.fromstring(raw)
        d = {k: clean(tx(root.find(k))) for k in ("사건명", "사건번호", "선고일자", "법원명", "판시사항", "판결요지", "참조조문", "참조판례", "판례내용")}
        d["판례일련번호"] = pid
        res["prec"][w] = d
    except Exception as e:
        res["prec"][w] = {"error": str(e)}
# 3) 법령해석례
for q in ["직무발명", "기술료", "공공연구기관", "이해충돌 사적이해관계자"]:
    raw = get(LIST, {"target": "expc", "type": "XML", "query": q, "display": 100})
    rows = []
    try:
        root = ET.fromstring(raw)
        for p in root.findall("expc"):
            rows.append({k: tx(p.find(k)) for k in ("법령해석례일련번호", "안건명", "안건번호", "질의기관명", "회신기관명", "회신일자")})
        res["expc_lists"][q] = {"total": tx(root.find("totalCnt")), "rows": rows, "raw": raw[:1500].decode("utf8", "ignore")}
    except Exception as e:
        res["expc_lists"][q] = {"error": str(e), "raw": raw[:300].decode("utf8", "ignore")}
KEY = re.compile(r"직무발명|기술료|보상금|공공연구기관|사적이해관계자")
pick = []
for q, v in res["expc_lists"].items():
    for r in v.get("rows", []):
        if KEY.search(r["안건명"]) and r["법령해석례일련번호"] not in pick:
            pick.append(r["법령해석례일련번호"])
for eid in pick[:25]:
    raw = get(BODY, {"target": "expc", "type": "XML", "ID": eid})
    try:
        root = ET.fromstring(raw)
        res["expc"][eid] = {k: clean(tx(root.find(k))) for k in ("안건명", "안건번호", "해석일자", "해석기관명", "질의요지", "회답", "이유")}
    except Exception as e:
        res["expc"][eid] = {"error": str(e)}
# 4) 법령 조문
LAWS = {"발명진흥법": ["10", "13", "15", "16"], "기술의 이전 및 사업화 촉진에 관한 법률": ["2", "19", "24"],
        "기술의 이전 및 사업화 촉진에 관한 법률 시행령": ["2", "24"], "국가연구개발혁신법": ["2", "16", "18"],
        "국가연구개발혁신법 시행령": ["41"], "공직자의 이해충돌 방지법": ["2", "5"], "공직자의 이해충돌 방지법 시행령": ["3"],
        "근로자참여 및 협력증진에 관한 법률": ["20"], "국가를 당사자로 하는 계약에 관한 법률 시행령": ["26"],
        "공공기관의 운영에 관한 법률": ["4", "5"]}
for name, arts in LAWS.items():
    raw = get(LIST, {"target": "law", "type": "XML", "query": name, "display": 20})
    mst = ""; full = ""
    try:
        for l in ET.fromstring(raw).findall("law"):
            if tx(l.find("법령명한글")).strip() == name:
                mst = tx(l.find("법령일련번호")); full = name; break
    except Exception as e:
        res["law"][name] = {"error": "list " + str(e)}; continue
    if not mst:
        res["law"][name] = {"error": "not found"}; continue
    raw = get(BODY, {"target": "law", "type": "XML", "MST": mst})
    try:
        root = ET.fromstring(raw)
        info = {"시행일자": tx(root.find(".//시행일자")), "공포번호": tx(root.find(".//공포번호")), "arts": {}}
        for u in root.iter("조문단위"):
            no = tx(u.find("조문번호")); br = tx(u.find("조문가지번호"))
            if tx(u.find("조문여부")) != "조문" or no not in arts or br: continue
            parts = [tx(u.find("조문내용"))]
            for h in u.iter("항"):
                parts.append(tx(h.find("항내용")))
                for ho in h.iter("호"):
                    parts.append("  " + tx(ho.find("호내용")))
                    for mok in ho.iter("목"):
                        parts.append("    " + tx(mok.find("목내용")))
            info["arts"][no] = clean("\n".join(x for x in parts if x))
        res["law"][name] = info
    except Exception as e:
        res["law"][name] = {"error": str(e)}
json.dump(res, open(os.path.join(OUT, "result.json"), "w"), ensure_ascii=False, indent=1)
print("prec", list(res["prec"]), "expc", len(res["expc"]), "law", {k: list(v.get("arts", {})) for k, v in res["law"].items()})
