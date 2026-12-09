#!/usr/bin/env python3
"""기관별(orgCd) 공공기관 규정 검색 → 직무발명·지식재산 규정 본문 수집 (0원)."""
import json, os, re, sys, time, urllib.parse, urllib.request
OUT = sys.argv[1] + "/pub"; os.makedirs(OUT, exist_ok=True)
B = "https://www.law.go.kr/LSW/"
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36", "Accept-Language": "ko-KR", "Referer": B + "schlPubRulSc.do"}
def get(url):
    time.sleep(0.8)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=40) as r: return r.read().decode("utf8", "ignore")
    except Exception as e: return "ERR " + str(e)
def txt(s):
    s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s); s = re.sub(r"<br\s*/?>|</p>|</div>|</li>|</tr>", "\n", s); s = re.sub(r"<[^>]+>", " ", s)
    s = s.replace("&nbsp;", " "); s = re.sub(r"[ \t]+", " ", s); return re.sub(r"\n\s*\n+", "\n", s).strip()
ORGS = dict(x.split(":") for x in """B410002:한국전력공사 B552041:한국수력원자력 B551893:한국남동발전 B552520:한국남부발전 B552070:한국동서발전 B552522:한국서부발전 B552521:한국중부발전 B551210:한국가스공사 B500001:한국수자원공사 B500004:한국도로공사 B552555:한국토지주택공사 B551457:한국철도공사 B551177:인천국제공항공사 B551178:한국공항공사 B551220:부산항만공사 B551504:인천항만공사 B551938:울산항만공사 B552782:여수광양항만공사 B410005:한국석유공사 B550373:한국지역난방공사 B551881:한전KPS B552059:한전KDN B550271:한국전력기술 B552093:한전원자력연료 B190001:한국조폐공사 B554644:한국광해광업공단 B551494:한국가스기술공사 B410019:한국가스안전공사 B551398:한국전기안전공사 B552149:한국농어촌공사 B552584:한국환경공단 B551378:수도권매립지관리공사 B554038:한국수산자원공단 B554035:한국해양교통안전공단 B553956:한국항로표지기술원 B553968:한국어촌어항공단 B554334:국가철도공단 B553881:한국교통안전공단 B550624:한국산업단지공단 B553530:한국에너지공단 B553023:한국원자력환경공단 B553991:국립공원공단 B553501:한국국토정보공사 B553931:해양환경공단 B553953:한국해양진흥공사 B553664:한국승강기안전공단 B554390:국토안전관리원 B554388:한국부동산원 B410004:대한석탄공사 B555234:한국도로교통공단 B551015:한국마사회 B551011:한국관광공사 B554010:새만금개발공사 B552518:한국환경산업기술원 B552845:한국농수산식품유통공사 B551391:제주국제자유도시개발센터 B551014:서울올림픽기념국민체육진흥공단 B552468:한국산업안전보건공단 B553977:한국산업안전보건공단2""".split())
QS = ["발명", "지식재산", "지식 재산", "특허", "산업재산", "기술이전", "기술료", "지적재산"]
rows = {}
for cd, org in ORGS.items():
    for q in QS:
        p = {"menuId": 11, "subMenuId": 59, "tabMenuId": 287, "section": "schlPubRulNm", "query": q, "outmax": 50, "pg": 1, "nwYn": "Y", "selSort": "10asc", "orgCd": cd}
        s = get(B + "schlPubRulSc.do?" + urllib.parse.urlencode(p))
        for seq, nm in re.findall(r"[a-zA-Z]+\(\s*'(\d{8,})'[^)]*\)[^>]*>(.*?)</a>", s, re.S):
            nm = txt(nm)
            if nm and seq not in rows: rows[seq] = {"org": org, "name": nm}
    print(org, sum(1 for r in rows.values() if r["org"] == org), flush=True)
json.dump(rows, open(f"{OUT}/list2.json", "w"), ensure_ascii=False, indent=1)
KEY = re.compile(r"발\s*명|지식\s*재산|특\s*허|산업\s*재산|기술\s*이전|기술\s*료|지적\s*재산")
old = {}
try: old = json.load(open(f"{OUT}/bodies.json"))["bodies"]
except Exception: pass
bodies = dict(old)
for seq, r in rows.items():
    if seq in bodies or not KEY.search(r["name"]) or re.search(r"정관|행동강령|노사협의회|성희롱|안전|공시", r["name"]): continue
    t = txt(get(B + f"schlPubRulInfoR.do?schlPubRulSeq={seq}"))
    bodies[seq] = {"name": f"({r['org']}) {r['name']}", "text": t[:150000]}
json.dump({"bodies": bodies}, open(f"{OUT}/bodies2.json", "w"), ensure_ascii=False)
print("rows", len(rows), "bodies", len(bodies))
for seq, b in bodies.items(): print("B", seq, b["name"], len(b["text"]))
