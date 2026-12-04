#!/usr/bin/env python3
"""법령해석례 우회 조회 — 국가법령정보센터 웹 화면(인증키 불필요) 후보 주소 시험 (값 0원)."""
import json, os, re, sys, time, urllib.parse, urllib.request
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
RAW = os.path.join(OUT, "raw4"); os.makedirs(RAW, exist_ok=True)
_last = [0.0]


def req(url, data=None, ref=None):
    g = time.monotonic() - _last[0]
    if g < 1.2:
        time.sleep(1.2 - g)
    h = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36",
         "Accept-Language": "ko-KR,ko;q=0.9"}
    if ref:
        h["Referer"] = ref
    if data is not None:
        data = urllib.parse.urlencode(data).encode()
        h["Content-Type"] = "application/x-www-form-urlencoded; charset=UTF-8"
        h["X-Requested-With"] = "XMLHttpRequest"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h), timeout=40) as r:
            _last[0] = time.monotonic()
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        _last[0] = time.monotonic()
        return e.code, e.read()
    except Exception as e:
        _last[0] = time.monotonic()
        return 0, str(e).encode()


def text(b):
    s = b.decode("utf8", "ignore")
    s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", s).strip()


Q = "직무발명"
tries = {
    "expcScListR_post": ("https://www.law.go.kr/LSW/expcScListR.do",
                         {"q": Q, "outmax": "50", "pg": "1", "section": "expcNm"}),
    "expcScListR_post2": ("https://www.law.go.kr/LSW/expcScListR.do", {"query": Q, "outmax": "50", "pg": "1"}),
    "expcSc_get": ("https://www.law.go.kr/LSW/expcSc.do?" + urllib.parse.urlencode({"query": Q}), None),
    "expcSc_get2": ("https://www.law.go.kr/LSW/expcSc.do?" + urllib.parse.urlencode({"menuId": "13", "query": Q}), None),
    "unSc_get": ("https://www.law.go.kr/LSW/unSc.do?" + urllib.parse.urlencode({"query": Q, "tabMenuId": "tab106"}), None),
    "totalSc": ("https://www.law.go.kr/LSW/totalSearch.do?" + urllib.parse.urlencode({"query": Q}), None),
    "unScListR_expc": ("https://www.law.go.kr/LSW/unScListR.do",
                       {"q": Q, "outmax": "50", "pg": "1", "section": "expc", "tabNo": "4"}),
}
rep = {}
for name, (url, data) in tries.items():
    st, b = req(url, data, ref="https://www.law.go.kr/LSW/expcSc.do")
    open(os.path.join(RAW, name + ".html"), "wb").write(b)
    s = b.decode("utf8", "ignore")
    seqs = sorted(set(re.findall(r"expcSeq[=\"':\s,(]+(\d{5,7})", s)))
    rep[name] = {"status": st, "len": len(b), "seqs": seqs[:60], "text": text(b)[:500]}
json.dump(rep, open(os.path.join(OUT, "expc_route.json"), "w"), ensure_ascii=False, indent=1)
for k, v in rep.items():
    print(k, v["status"], v["len"], len(v["seqs"]), v["seqs"][:8], "|", v["text"][:160])
