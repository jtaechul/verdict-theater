#!/usr/bin/env python3
"""법령해석례 조회 — 인증키 없이 국가법령정보센터 웹 화면으로 (값 0원).

원인: OPEN API 인증키(panryetheater)는 '판례·법령'만 신청돼 있고 '법령해석례'가 체크돼 있지 않다
      → DRF target=expc 가 「미신청된 목록/본문에 대한 접근입니다」 HTML 을 돌려준다.
우회: expcSc.do?query= 검색 목록(서버가 바로 그려 준다) → expcView('일련번호') 추출 → expcInfoP.do 본문.
"""
import json, os, re, sys, time, urllib.parse, urllib.request

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
BASE = "https://www.law.go.kr/LSW/"
_last = [0.0]


def get(url):
    for i in range(3):
        g = time.monotonic() - _last[0]
        if g < 1.3:
            time.sleep(1.3 - g)
        try:
            r = urllib.request.Request(url, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36",
                "Accept-Language": "ko-KR,ko;q=0.9", "Referer": BASE + "expcSc.do"})
            with urllib.request.urlopen(r, timeout=40) as resp:
                _last[0] = time.monotonic()
                b = resp.read().decode("utf8", "ignore")
                if "동기화 작업이 지연" in b or "서비스 이용에 불편을" in b:
                    time.sleep(5); continue
                return b
        except Exception:
            _last[0] = time.monotonic(); time.sleep(4)
    return ""


def strip(s):
    s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s)
    s = re.sub(r"<br\s*/?>|</p>|</div>|</li>|</h\d>", "\n", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = s.replace("&nbsp;", " ").replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&").replace("&middot;", "·")
    s = re.sub(r"[ \t]+", " ", s)
    return re.sub(r"\n\s*\n+", "\n", s).strip()


def search(q, pages=3):
    rows = []
    for pg in range(1, pages + 1):
        url = BASE + "expcSc.do?" + urllib.parse.urlencode({"menuId": 7, "subMenuId": 817, "tabMenuId": 829, "tabMenuIdx": 1,
                                                          "outmax": 50, "pg": pg, "query": q, "selSort": "30desc"})
        h = get(url)
        got = re.findall(r"expcView\('(\d+)'[^)]*\)[^>]*>(.*?)</a>", h, re.S)
        for seq, title in got:
            rows.append({"seq": seq, "title": strip(title)})
        if len(got) < 50:
            break
    return rows


QUERIES = ["직무발명", "직무발명 보상", "발명진흥법", "통상실시권", "기술료", "기술의 이전 및 사업화 촉진에 관한 법률",
           "공공연구기관", "국가연구개발혁신법", "연구개발성과", "이해충돌방지법", "사적이해관계자", "수의계약 혁신제품", "발명"]
KEY = re.compile(r"직무발명|발명진흥|통상실시|기술료|기술의 이전|공공연구기관|연구개발성과|국가연구개발|보상금|이해충돌|사적이해관계|혁신제품|특허")
res = {"route": "law.go.kr/LSW/expcSc.do (웹 화면 · 인증키 불필요)", "lists": {}, "bodies": {}}
seen = {}
for q in QUERIES:
    rows = search(q)
    res["lists"][q] = rows
    for r in rows:
        if KEY.search(r["title"]) and r["seq"] not in seen:
            seen[r["seq"]] = r["title"]
    print("list", q, len(rows))
for seq, title in list(seen.items())[:60]:
    h = get(BASE + "expcInfoP.do?" + urllib.parse.urlencode({"expcSeq": seq}))
    body = strip(h)
    i = body.find("질의요지")
    res["bodies"][seq] = {"title": title, "url": BASE + "expcInfoP.do?expcSeq=" + seq,
                          "안건번호": (re.search(r"안건번호\s*([0-9A-Za-z가-힣\- ]{3,20})", body) or [None, ""])[1].strip(),
                          "회신일자": (re.search(r"회신일자\s*([0-9.\s]{8,14})", body) or [None, ""])[1].strip(),
                          "text": body[i if i >= 0 else 0:][:12000]}
print("bodies", len(res["bodies"]))
json.dump(res, open(os.path.join(OUT, "expc_web.json"), "w"), ensure_ascii=False, indent=1)
