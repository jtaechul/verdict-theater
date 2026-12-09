#!/usr/bin/env python3
import json, os, re, sys, time, urllib.request
OUT = sys.argv[1] + "/pub"; os.makedirs(OUT, exist_ok=True)
H = {"User-Agent": "Mozilla/5.0 Chrome/120", "Accept-Language": "ko-KR"}
def get(u):
    time.sleep(1)
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=40) as r: return r.read().decode("utf8", "ignore")
    except Exception as e: return "ERR " + str(e)
def txt(s):
    s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s); s = re.sub(r"<br\s*/?>|</p>|</div>|</li>|</tr>", "\n", s); s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t]+", " ", s.replace("&nbsp;", " "))).strip()
out = {}
for seq in ["2200000123261", "2200000148759", "2200000092645"]:
    out[seq] = txt(get(f"https://www.law.go.kr/LSW/schlPubRulInfoR.do?schlPubRulSeq={seq}"))[:150000]
# ALIO 탐색
al = {}
for u in ["https://www.alio.go.kr/search/search.do?query=%EC%A7%81%EB%AC%B4%EB%B0%9C%EB%AA%85",
          "https://www.alio.go.kr/occasional/regulationList.do?word=%EC%A7%81%EB%AC%B4%EB%B0%9C%EB%AA%85"]:
    s = get(u); al[u] = txt(s)[:3000]
json.dump({"bodies": out, "alio": al}, open(f"{OUT}/bodies3.json", "w"), ensure_ascii=False)
for k, v in out.items(): print("B", k, len(v), v[:80].replace("\n", " "))
for k, v in al.items(): print("A", k, v[:600].replace("\n", " "))
