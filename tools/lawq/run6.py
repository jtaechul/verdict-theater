#!/usr/bin/env python3
"""법령 전문 조회(값 0원) — 국가공무원 직무발명 규정·이해충돌방지법·행동강령 등."""
import json, os, re, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
OC = os.environ.get("LAW_OC") or "panryetheater"
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LIST = "https://www.law.go.kr/DRF/lawSearch.do"; BODY = "https://www.law.go.kr/DRF/lawService.do"
_last = [0.0]
def get(base, p):
    p = dict(p, OC=OC); url = base + "?" + urllib.parse.urlencode(p)
    for i in range(4):
        g = time.monotonic() - _last[0]
        if g < 1.2: time.sleep(1.2 - g)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "verdict-theater/1.0"}), timeout=40) as r:
                _last[0] = time.monotonic(); return r.read()
        except Exception as e:
            _last[0] = time.monotonic(); time.sleep([2, 5, 12, 0][i])
    return b""
def tx(el): return (el.text or "") if el is not None else ""
def clean(s):
    s = re.sub(r"<br\s*/?>", "\n", s or ""); s = re.sub(r"<[^>]+>", "", s); return re.sub(r"\n{3,}", "\n\n", s).strip()
NAMES = ["국가공무원 등 직무발명의 처분ㆍ관리 및 보상 등에 관한 규정", "공직자의 이해충돌 방지법", "공직자의 이해충돌 방지법 시행령",
         "공무원 행동강령", "부패방지 및 국민권익위원회의 설치와 운영에 관한 법률", "공기업ㆍ준정부기관 계약사무규칙", "발명진흥법"]
res = {}
for name in NAMES:
    raw = get(LIST, {"target": "law", "type": "XML", "query": name, "display": 20})
    mst = ""; cands = []
    try:
        for l in ET.fromstring(raw).findall("law"):
            nm = tx(l.find("법령명한글")).strip(); cands.append(nm)
            if nm.replace("·", "ㆍ") == name.replace("·", "ㆍ"):
                mst = tx(l.find("법령일련번호")); break
    except Exception as e:
        res[name] = {"error": "list " + str(e)}; continue
    if not mst:
        res[name] = {"error": "not found", "cands": cands}; continue
    raw = get(BODY, {"target": "law", "type": "XML", "MST": mst})
    try:
        root = ET.fromstring(raw)
        info = {"시행일자": tx(root.find(".//시행일자")), "arts": {}}
        for u in root.iter("조문단위"):
            if tx(u.find("조문여부")) != "조문": continue
            no = tx(u.find("조문번호")); br = tx(u.find("조문가지번호"))
            key = no + ("의" + br if br else "")
            parts = [tx(u.find("조문내용"))]
            for h in u.iter("항"):
                parts.append(tx(h.find("항내용")))
                for ho in h.iter("호"):
                    parts.append("  " + tx(ho.find("호내용")))
                    for mok in ho.iter("목"):
                        parts.append("    " + tx(mok.find("목내용")))
            info["arts"][key] = clean("\n".join(x for x in parts if x))
        res[name] = info
    except Exception as e:
        res[name] = {"error": str(e)}
json.dump(res, open(os.path.join(OUT, "laws6.json"), "w"), ensure_ascii=False, indent=1)
print({k: (len(v.get("arts", {})), v.get("시행일자"), v.get("error")) for k, v in res.items()})
