#!/usr/bin/env python3
"""ALIO 내부규정 파일 내려받기 (0원). 입력: data/lawq/alio_files.json [{seq,org,title,fileNo,fileNm}]"""
import json, os, re, sys, time, urllib.request
OUT = sys.argv[1] + "/alio"; os.makedirs(OUT, exist_ok=True)
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36", "Referer": "https://www.alio.go.kr/occasional/ruleList.do"}
items = json.load(open("data/lawq/alio_files.json"))
rep = []
for it in items:
    time.sleep(0.8)
    ext = it["fileNm"].rsplit(".", 1)[-1].lower()
    name = re.sub(r'[\\/:*?"<>|\s]+', "_", f'{it["org"]}__{it["title"]}')[:120] + "." + ext
    try:
        with urllib.request.urlopen(urllib.request.Request(f'https://www.alio.go.kr/download/rulefiledown.json?fileNo={it["fileNo"]}', headers=H), timeout=60) as r:
            b = r.read()
        open(os.path.join(OUT, name), "wb").write(b); rep.append([name, len(b), b[:8].hex()])
    except Exception as e:
        rep.append([name, 0, str(e)[:80]])
json.dump(rep, open(OUT + "/_report.json", "w"), ensure_ascii=False, indent=1)
for r in rep: print("F", r)
