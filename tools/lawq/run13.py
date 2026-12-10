#!/usr/bin/env python3
import json, os, re, sys, time, urllib.parse, urllib.request, subprocess
OUT = sys.argv[1] + "/att"; os.makedirs(OUT, exist_ok=True)
OC = os.environ.get("LAW_OC") or "panryetheater"
H = {"User-Agent": "Mozilla/5.0 Chrome/120", "Referer": "https://www.alio.go.kr/occasional/ruleList.do"}
def get(u, raw=False):
    time.sleep(0.8)
    with urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60) as r: b = r.read()
    return b if raw else b.decode("utf8", "ignore")
res = {}
for q in ["2009다75178", "2009다91507"]:
    s = get("https://www.law.go.kr/DRF/lawSearch.do?" + urllib.parse.urlencode({"OC": OC, "target": "prec", "type": "XML", "query": q, "display": 20}))
    ids = re.findall(r"<판례일련번호>(\d+)</판례일련번호>", s)
    res[q] = {"search": s[:300], "ids": ids}
    for i in ids[:2]:
        d = get(f"https://www.law.go.kr/DRF/lawService.do?OC={OC}&target=prec&type=XML&ID={i}")
        res[q][i] = d
for w in ["행동강령"]:
    r = json.loads(get("https://www.alio.go.kr/occasional/findRuleList.json?type=title&word=" + urllib.parse.quote(w) + "&pageNo=1&divis=&apbaId=C0560"))
    lst = [x for x in (r.get("data") or {}).get("result", []) if "해양환경" in x["pname"]]
    if not lst:
        for p in range(1, 40):
            r = json.loads(get(f"https://www.alio.go.kr/occasional/findRuleList.json?type=title&word={urllib.parse.quote(w)}&pageNo={p}&divis="))
            rr = (r.get("data") or {}).get("result") or []
            lst += [x for x in rr if "해양환경공단" in x["pname"]]
            if len(rr) < 10 or lst: break
    res["koem"] = lst
    for x in lst[:2]:
        d = json.loads(get(f"https://www.alio.go.kr/occasional/findRuleDtl.json?seq={x['seq']}"))["data"]
        fs = [(int(a.split('|')[0]), a.split('|', 1)[1]) for a in d["bFiles"].split(",") if "|" in a]
        no, nm = max(fs); ext = nm.rsplit(".", 1)[-1].lower()
        fp = f"{OUT}/koem_conduct.{ext}"; open(fp, "wb").write(get(f"https://www.alio.go.kr/download/rulefiledown.json?fileNo={no}", raw=True))
        subprocess.run(["npx", "-y", "kordoc@4.22.13", fp, "-o", f"{OUT}/koem_conduct.md"], timeout=300)
        res["koem_file"] = nm
json.dump(res, open(f"{OUT}/att.json", "w"), ensure_ascii=False)
print("ids", {k: v.get("ids") for k, v in res.items() if isinstance(v, dict)}, res.get("koem_file"), [x["title"] for x in res.get("koem", [])])
