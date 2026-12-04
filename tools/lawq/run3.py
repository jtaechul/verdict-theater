#!/usr/bin/env python3
"""법령해석례(target=expc) 진단 · 조회 — 인증키 두 가지 × 형식 세 가지를 견주어 원인을 찾는다 (값 0원)."""
import json, os, re, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
SECRET = os.environ.get("LAW_OC_SECRET", "").strip()
KEYS = [("secret", SECRET)] if SECRET else []
KEYS.append(("default", "panryetheater"))
LIST = "https://www.law.go.kr/DRF/lawSearch.do"
BODY = "https://www.law.go.kr/DRF/lawService.do"
_last = [0.0]
def get(base, p):
    url = base + "?" + urllib.parse.urlencode(p)
    for i in range(3):
        g = time.monotonic() - _last[0]
        if g < 1.2: time.sleep(1.2 - g)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 verdict-theater/1.0"})
            with urllib.request.urlopen(req, timeout=40) as r:
                _last[0] = time.monotonic(); return r.status, dict(r.headers), r.read()
        except urllib.error.HTTPError as e:
            _last[0] = time.monotonic(); return e.code, dict(e.headers), e.read()
        except Exception as e:
            _last[0] = time.monotonic(); time.sleep(3)
            err = str(e)
    return 0, {}, err.encode()
def text_of(b):
    s = b.decode("utf8", "ignore")
    s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s)
    s = re.sub(r"<[^>]+>", " ", s); s = re.sub(r"\s+", " ", s)
    return s.strip()
def mask(s): return s.replace(SECRET, "***") if SECRET else s
diag = {"secret_present": bool(SECRET), "secret_len": len(SECRET), "same_as_default": SECRET == "panryetheater", "tries": []}
good = None
for name, oc in KEYS:
    for target, q in [("prec", "직무발명보상금"), ("expc", "직무발명")]:
        for typ in ["XML", "JSON", "HTML"]:
            st, hd, b = get(LIST, {"OC": oc, "target": target, "type": typ, "query": q, "display": 20})
            t = {"key": name, "target": target, "type": typ, "status": st, "ctype": hd.get("Content-Type", ""), "len": len(b),
                 "head": mask(b[:400].decode("utf8", "ignore")), "text": mask(text_of(b)[:600])}
            if target == "expc" and typ == "XML":
                try:
                    root = ET.fromstring(b); t["xml_ok"] = True; t["totalCnt"] = (root.findtext("totalCnt") or "")
                    if good is None: good = (name, oc)
                except Exception as e:
                    t["xml_ok"] = False; t["xml_err"] = str(e)
            if target == "expc" and typ == "JSON":
                try:
                    j = json.loads(b); t["json_ok"] = True
                    if good is None: good = (name, oc, "JSON")
                except Exception as e: t["json_ok"] = False
            diag["tries"].append(t)
json.dump(diag, open(os.path.join(OUT, "expc_diag.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in diag.items() if k != "tries"}, ensure_ascii=False))
for t in diag["tries"]:
    print(t["key"], t["target"], t["type"], t["status"], t["ctype"], t["len"], t.get("xml_ok"), t.get("totalCnt"), "|", t["text"][:200])
# 되는 키가 있으면 실제 조회
res = {"lists": {}, "bodies": {}}
if good:
    oc = good[1]
    KEY = re.compile(r"직무발명|기술료|보상|공공연구기관|이해충돌|사적이해관계자|발명")
    for q in ["직무발명", "직무발명 보상", "기술료", "공공연구기관", "기술이전", "이해충돌", "사적이해관계자", "통상실시권", "발명진흥법", "기술의 이전 및 사업화 촉진에 관한 법률", "국가연구개발혁신법"]:
        for scope in (1, 2):
            st, hd, b = get(LIST, {"OC": oc, "target": "expc", "type": "XML", "query": q, "display": 100, "search": scope})
            rows = []
            try:
                root = ET.fromstring(b)
                for p in root.findall("expc"):
                    rows.append({c.tag: (c.text or "") for c in p})
                res["lists"][f"{q}|{scope}"] = {"total": root.findtext("totalCnt"), "rows": rows}
            except Exception as e:
                res["lists"][f"{q}|{scope}"] = {"error": str(e), "text": text_of(b)[:300]}
    ids = []
    for v in res["lists"].values():
        for r in v.get("rows", []):
            i = r.get("법령해석례일련번호") or r.get("id") or ""
            if i and KEY.search(r.get("안건명", "")) and i not in ids: ids.append(i)
    for i in ids[:40]:
        st, hd, b = get(BODY, {"OC": oc, "target": "expc", "type": "XML", "ID": i})
        try:
            root = ET.fromstring(b)
            res["bodies"][i] = {c.tag: re.sub(r"<[^>]+>", "", c.text or "").strip() for c in root}
        except Exception as e:
            res["bodies"][i] = {"error": str(e), "text": text_of(b)[:300]}
    print("lists", {k: (v.get("total"), len(v.get("rows", []))) for k, v in res["lists"].items()})
    print("bodies", len(res["bodies"]))
json.dump(res, open(os.path.join(OUT, "expc.json"), "w"), ensure_ascii=False, indent=1)
