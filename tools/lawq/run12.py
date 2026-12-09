#!/usr/bin/env python3
"""ALIO 내부규정: 지식재산·직무발명·기술료·성과공유·연구개발 규정 전부 목록→최신 첨부 내려받기→텍스트 변환→핵심 조문 추출 (0원)"""
import json, os, re, sys, time, subprocess, urllib.parse, urllib.request
OUT = sys.argv[1] + "/alio"; os.makedirs(OUT + "/raw", exist_ok=True); os.makedirs(OUT + "/md", exist_ok=True)
B = "https://www.alio.go.kr"
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36", "Referer": B + "/occasional/ruleList.do"}
def get(path, raw=False):
    for t in range(3):
        try:
            time.sleep(0.5)
            with urllib.request.urlopen(urllib.request.Request(B + path, headers=H), timeout=60) as r:
                b = r.read(); return b if raw else json.loads(b)
        except Exception as e:
            err = e; time.sleep(2)
    raise err
KW = ["직무발명", "지식재산", "지적재산", "발명", "특허", "산업재산", "기술료", "기술이전", "연구개발", "기술개발", "성과공유"]
rules = {}
for w in KW:
    for p in range(1, 60):
        r = get(f"/occasional/findRuleList.json?type=title&word={urllib.parse.quote(w)}&pageNo={p}&divis=")
        res = (r.get("data") or {}).get("result") or []
        for x in res: rules[x["seq"]] = {"seq": x["seq"], "org": x["pname"], "title": x["title"].strip(), "type": x["apbaType"], "date": x["ruleStDa"]}
        if len(res) < 10: break
print("list", len(rules), flush=True)
IP = re.compile(r"직무\s*발명|지식\s*재산|지적\s*재산|발명|특허|산업\s*재산|기술료|기술\s*이전|성과\s*공유")
EX = re.compile(r"지식재산공제|보증|연구수당|연구노트|보안관리|민간전문가|벤처확인|수요발굴|해산|정관|윤리헌장|고객서비스|상조회|도서관|해외지식재산센터|행동강령|평생교육|영재교육|원장추천|인권경영|핵심서비스|적극행정|특허조사분석|자산배분|저자|권리화 지원|이해충돌|논문")
sel = [x for x in rules.values() if (IP.search(x["title"]) or x["type"] != "A2005") and not EX.search(x["title"] + x["org"])]
print("sel", len(sel), flush=True)
TN = {"A2001": "공기업(시장형)", "A2002": "공기업(준시장형)", "A2003": "준정부(기금)", "A2004": "준정부(위탁)", "A2005": "기타공공기관"}
meta = []
for x in sel:
    try:
        d = get(f"/occasional/findRuleDtl.json?seq={x['seq']}")["data"]
        fs = [(int(s.split("|", 1)[0]), s.split("|", 1)[1]) for s in (d.get("bFiles") or "").split(",") if "|" in s]
        fs = [f for f in fs if not f[1].lower().endswith(".zip")]
        if not fs: continue
        no, nm = max(fs)
        ext = nm.rsplit(".", 1)[-1].lower()
        name = re.sub(r'[\\/:*?"<>|\s()·]+', "_", f"{x['org']}__{x['title']}")[:110]
        b = get(f"/download/rulefiledown.json?fileNo={no}", raw=True)
        fp = f"{OUT}/raw/{name}.{ext}"; open(fp, "wb").write(b)
        meta.append({**x, "typeNm": TN.get(x["type"], x["type"]), "fileNo": no, "fileNm": nm, "name": name, "ext": ext, "bytes": len(b)})
    except Exception as e:
        meta.append({**x, "err": str(e)[:100]})
json.dump(meta, open(f"{OUT}/meta.json", "w"), ensure_ascii=False, indent=1)
print("downloaded", sum(1 for m in meta if "bytes" in m), flush=True)
# 변환
for m in meta:
    if "bytes" not in m: continue
    src = f"{OUT}/raw/{m['name']}.{m['ext']}"; dst = f"{OUT}/md/{m['name']}.md"
    try:
        subprocess.run(["npx", "-y", "kordoc@4.22.13", src, "-o", dst], timeout=180, capture_output=True)
        m["md"] = os.path.exists(dst) and os.path.getsize(dst) > 200
    except Exception as e:
        m["md"] = False
    if not m["md"] and m["ext"] == "pdf":
        subprocess.run(["pdftotext", "-layout", src, dst], timeout=120, capture_output=True); m["md"] = os.path.exists(dst) and os.path.getsize(dst) > 200
json.dump(meta, open(f"{OUT}/meta.json", "w"), ensure_ascii=False, indent=1)
print("converted", sum(1 for m in meta if m.get("md")), "of", len(meta))
