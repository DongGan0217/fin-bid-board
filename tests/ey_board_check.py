#!/usr/bin/env python3
"""V-9 보드 점검(3단계 C-3, 시안 t_20de06cf · 설계서 §7 S-1~S-10) — 시험본 bids.json(§8 계약)으로 실브라우저 확인.

  /usr/bin/python3 tests/ey_board_check.py --out <캡처·결과 폴더> [--fixture tests/fixtures/bids_ey.json]

docs/를 띄우고 data/bids.json 요청만 시험본으로 바꿔 준다(운영 bids.json은 건드리지 않음). 기준 시각 ?now=2026-12-01T10:00.
390·1280 × 라이트·다크마다 S-1~S-10 판정 + 새 요소 대비(4.5:1) + 카드 높이(시안 100·124 / 78·102) + 콘솔 오류,
화면 캡처(목록 EY·전체, 기관별 EY 0건 기관, 상세 홈페이지 대상·비대상 빈값·메뉴 경로·나라장터). 결과 <out>/ey_check.json.
"""
import argparse
import calendar
import datetime
import json
import os
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import board_harness as H  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOW = "2026-12-01T10:00"
EY_NOTE = "자동 분류 · 비대상도 꼭 검토하세요"
CARD_H = {"m": [100, 124], "pc": [78, 102]}

CONTRAST_JS = r"""(sels) => {
 const parse = c => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number);
   return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; };
 const over = (t, b) => [0,1,2].map(i => t[i]*t[3] + b[i]*(1-t[3])).concat([1]);
 const bgOf = el => { const L = []; for (let e = el; e; e = e.parentElement) { const c = parse(getComputedStyle(e).backgroundColor);
     if (c && c[3] > 0) { L.push(c); if (c[3] >= 1) break; } } let a = [255,255,255,1]; for (let i = L.length-1; i >= 0; i--) a = over(L[i], a); return a; };
 const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4); }; return 0.2126*f(c[0])+0.7152*f(c[1])+0.0722*f(c[2]); };
 const out = {};
 for (const [k, s] of Object.entries(sels)) { const e = document.querySelector(s); if (!e) { out[k] = null; continue; }
   const bg = bgOf(e), fg = over(parse(getComputedStyle(e).color), bg), x = lum(fg), y = lum(bg);
   out[k] = Math.round((Math.max(x,y)+0.05)/(Math.min(x,y)+0.05)*100)/100; }
 return out; }"""

PROBES_LIST = {"세그먼트 선택": ".seg>.sg.on", "세그먼트 비선택": ".seg>.sg:not(.on)", "EY 안내문": ".ey-note>span:last-child",
               "출처 라벨": ".xa-sl>.src", "출처 칩 선택": '.chips[aria-label="출처"] .c.on', "출처 칩 비선택": '.chips[aria-label="출처"] .c:not(.on)',
               "(기존) 칩 줄 머리 .lb": '.chips[aria-label="출처"] .lb'}
EXISTING = {"(기존) 칩 줄 머리 .lb"}   # 기존 '주제' 머리와 같은 컴포넌트(운영 값 그대로) — 판정에서 빼고 따로 보고
PROBES_ALL = {"EY 비대상 라벨": ".xa-sl>.eyx", "비대상 사업명": ".xa-bid.nx .b2"}
PROBES_DET = {"판정 사유": ".eyj .r>b", "판정 라벨": ".eyj .r>span:not(.bd)", "EY 배지": ".eyj .bd", "원문 보기 링크": ".kv a.lk",
              "메뉴 경로": ".kv>b small"}


def cutoff(today, months):
    y, m = divmod(today.year * 12 + today.month - 1 - months, 12)
    m += 1
    return datetime.date(y, m, min(today.day, calendar.monthrange(y, m)[1])).isoformat()


def nx(b):
    return b.get("ey") in ("비대상", False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--fixture", default=os.path.join(ROOT, "tests", "fixtures", "bids_ey.json"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    body = open(a.fixture, encoding="utf-8").read()
    d = json.loads(body)
    c1 = cutoff(datetime.date(2026, 12, 1), 1)
    in1 = [b for b in d["bids"] if b["posted"][:10] >= c1]
    want = {"ey": sum(1 for b in in1 if not nx(b)), "all": len(in1), "nx": sum(1 for b in in1 if nx(b))}
    orgs_with = {b["org_id"] for b in in1}
    ey0 = sorted({b["org_id"] for b in in1} - {b["org_id"] for b in in1 if not nx(b)})
    org_names = {b["org_id"]: b["org"] for b in d["bids"]}
    sectors_present = []
    org_sector = {b["org_id"]: b["sector"] for b in d["bids"]}
    for s in d["meta"]["sectors"]:
        if any(org_sector.get(o) == s for o in org_sector):
            sectors_present.append(s)
    web_ok = [b for b in in1 if b["source"] == "web" and "스마트캠퍼스" in b["title"]][0]
    web_empty = [b for b in in1 if b["source"] == "web" and not b["closes"] and not b["budget"] and not b["dept"] and nx(b)][0]
    web_menu = [b for b in in1 if b["menu_path"]][0]
    g2b = [b for b in in1 if b["source"] == "g2b" and not nx(b)][0]
    closed = [b for b in in1 if b["closes"] and b["closes"][:16].replace(" ", "T") < NOW and b.get("status") != "취소공고"][0]
    res = {"fixture": a.fixture, "want": want, "ey0_orgs": [org_names[o] for o in ey0], "views": {}, "console_errors": [], "shots": []}

    srv, base0 = H.serve()
    root = base0.split("index.html")[0]
    with sync_playwright() as p:
        br = p.chromium.launch()
        for vname in ("m", "pc"):
            for scheme in ("light", "dark"):
                ctx = H.new_context(br, vname, scheme)
                ctx.route("**/data/bids.json", lambda r: r.fulfill(status=200, content_type="application/json", body=body))
                errs = []
                R = res["views"]["%s-%s" % (vname, scheme)] = {}

                def page(h, query=""):
                    pg = ctx.new_page()
                    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
                    pg.on("pageerror", lambda x: errs.append("pageerror: %s" % x))
                    pg.goto(root + "index.html?now=" + NOW + query + h, wait_until="networkidle")
                    pg.wait_for_selector("#app .xa-bid, #app .xa-co, #app .xa-ms, #app .a-hint")
                    pg.evaluate("document.fonts.ready")
                    pg.wait_for_timeout(300)
                    return pg

                def shot(pg, name, full=False):
                    f = os.path.join(a.out, "%s-%s-%s.png" % (vname, scheme, name))
                    pg.screenshot(path=f, full_page=full)
                    res["shots"].append(f)

                # ── 목록(EY 기본) S-1·S-2·S-4 ──
                pg = page("#/latest")
                g = pg.evaluate("""() => { const r = e => e.getBoundingClientRect(), q = s => document.querySelector(s);
                  const sg = [...document.querySelectorAll('.seg>.sg')], note = q('.ey-note>span:last-child');
                  const st = q('#app .chips[aria-label="상태"]'), src = q('#app .chips[aria-label="출처"]');
                  return {seg: sg.map(e => e.textContent.trim()), on: sg.filter(e => e.classList.contains('on')).map(e => e.dataset.v),
                    segH: Math.round(r(q('.seg')).height), btn: sg.map(e => [Math.round(r(e).width), Math.round(r(e).height)]),
                    note: note.textContent, noteClipped: note.scrollWidth > note.clientWidth + 1, noteH: Math.round(r(q('.ey-note')).height),
                    noteBelowSeg: r(q('.ey-note')).top >= r(q('.seg')).bottom - 1,
                    noteRightOfSeg: r(q('.ey-note')).left >= r(q('.seg')).right - 1 && Math.abs((r(q('.ey-note')).top + r(q('.ey-note')).bottom) - (r(q('.seg')).top + r(q('.seg')).bottom)) <= 4, noteAboveChips: r(q('.ey-note')).bottom <= r(st).top + 1,
                    srcRow: !!src && r(src).top >= r(st).bottom - 1, srcLabels: src ? [...src.querySelectorAll('button')].map(b => b.firstChild.textContent.trim()) : [],
                    cards: document.querySelectorAll('#app .xa-bid').length, nx: document.querySelectorAll('#app .xa-bid.nx').length,
                    heights: [...new Set([...document.querySelectorAll('#app .xa-bid')].map(e => Math.round(r(e).height)))].sort((a,b)=>a-b),
                    firstCardY: Math.round(r(q('#app .xa-bid')).top), labelOverlap: [...document.querySelectorAll('#app .xa-bid')].filter(c => {
                      const s = c.querySelector('.xa-sl'), o = c.querySelector('.og'); if (!s || !o) return false;
                      const a = r(s), b = r(o); return a.left < b.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1; }).length,
                    overflowX: document.documentElement.scrollWidth > innerWidth}; }""")
                g["contrast"] = pg.evaluate(CONTRAST_JS, PROBES_LIST)
                R["latest_ey"] = g
                shot(pg, "N-M1-latest-ey" if vname == "m" else "N-P1-latest-ey")
                # 출처 칩 홈페이지 → 카드 모두 홈페이지 라벨
                pg.click('#app .chips[aria-label="출처"] button[data-v="web"]')
                pg.wait_for_timeout(150)
                R["src_web"] = pg.evaluate("""() => ({cards: document.querySelectorAll('#app .xa-bid').length,
                  labels: [...new Set([...document.querySelectorAll('#app .xa-sl>.src')].map(e => e.textContent))]})""")
                pg.click('#app .chips[aria-label="출처"] button[data-v="all"]')
                # ── 전체 보기 S-3 ──
                pg.click('.seg>.sg[data-v="all"]')
                pg.wait_for_timeout(200)
                g2 = pg.evaluate("""() => { const q = s => document.querySelector(s), cs = e => getComputedStyle(e).color;
                  const nx = q('#app .xa-bid.nx .b2'), ok = q('#app .xa-bid:not(.nx) .b2');
                  return {cards: document.querySelectorAll('#app .xa-bid').length, nx: document.querySelectorAll('#app .xa-bid.nx').length,
                    eyx: [...new Set([...document.querySelectorAll('#app .xa-bid.nx .eyx')].map(e => e.textContent))],
                    eyxOnTarget: document.querySelectorAll('#app .xa-bid:not(.nx) .eyx').length,
                    dim: nx && ok ? cs(nx) !== cs(ok) : null, on: q('.seg>.sg.on').dataset.v,
                    heights: [...new Set([...document.querySelectorAll('#app .xa-bid')].map(e => Math.round(e.getBoundingClientRect().height)))].sort((a,b)=>a-b)}; }""")
                g2["contrast"] = pg.evaluate(CONTRAST_JS, PROBES_ALL)
                R["latest_all"] = g2
                pg.evaluate("(() => { const e = document.querySelector('#app .xa-bid.nx'); window.scrollTo(0, e.getBoundingClientRect().top + scrollY - 300); })()")
                pg.wait_for_timeout(150)
                shot(pg, "N-M2-latest-all" if vname == "m" else "N-P1-latest-all")
                # ── S-7: 전체 선택이 기관별·검색·사전규격으로 유지, 새로 열면 EY 대상 ──
                keep = {}
                for h in ("#/org", "#/search?q=" + "구축", "#/prespec", "#/latest"):
                    pg.evaluate("h => { location.hash = h; }", h)
                    pg.wait_for_timeout(300)
                    keep[h] = pg.evaluate("(document.querySelector('.seg>.sg.on')||{dataset:{}}).dataset.v || null")
                R["s7_keep"] = keep
                R["s7_storage"] = pg.evaluate("Object.keys(localStorage)")
                pg.reload(wait_until="networkidle")
                pg.wait_for_selector("#app .xa-bid")
                R["s7_reload_on"] = pg.evaluate("document.querySelector('.seg>.sg.on').dataset.v")
                pg.close()
                # ── 기관별 S-5·S-6 ──
                pg = page("#/org")
                o = pg.evaluate("""() => ({sectors: [...document.querySelectorAll('#app .xa-orgs .xa-st b')].map(e => e.textContent),
                  heads: [...document.querySelectorAll('#app .xa-orgs .xa-st small')].map(e => e.textContent),
                  off: [...document.querySelectorAll('#app .xa-co.off')].map(e => [e.querySelector('.tx b').textContent, e.querySelector('.tx span').textContent,
                        +getComputedStyle(e).opacity, getComputedStyle(e.querySelector('.tx b')).color]),
                  onColor: (() => { const e = document.querySelector('#app .xa-co:not(.off) .tx b'); return e ? getComputedStyle(e).color : null; })()})""")
                R["org"] = o
                if vname == "m":
                    pg.evaluate("(() => { const e = [...document.querySelectorAll('#app .xa-co.off')].find(x => /EY 대상 공고 없음/.test(x.textContent)); window.scrollTo(0, e.getBoundingClientRect().top + scrollY - 260); })()")
                    pg.wait_for_timeout(150)
                    shot(pg, "N-M3-org-ey0")
                else:
                    shot(pg, "org-ey0", full=True)
                pg.close()
                # ── 상세 S-8·S-9·S-10 ──
                det = {}
                for name, b in (("web_ey", web_ok), ("web_empty", web_empty), ("web_menu", web_menu), ("g2b", g2b), ("closed", closed)):
                    pg = page("#/bid/" + b["key"])
                    pg.wait_for_selector("#sheet .sheet")
                    pg.wait_for_timeout(200)
                    x = pg.evaluate("""() => { const sh = document.querySelector('#sheet .sheet'), t = sh.querySelector('.dt-t');
                      const kv = {}; sh.querySelectorAll('.kv').forEach(k => { kv[k.querySelector('span').textContent] = k.querySelector('b').innerText.replace(/\\n/g, ' | '); });
                      const cta = sh.querySelector('.cta');
                      return {eyjAfterTitle: !!t && !!t.nextElementSibling && t.nextElementSibling.classList.contains('eyj'),
                        eyBadge: (sh.querySelector('.eyj .bd')||{}).textContent || null, eyReason: (sh.querySelector('.eyj .r>b')||{}).textContent || null,
                        eyNoteInSheet: sh.innerText.indexOf('비대상도 꼭 검토') >= 0, kv,
                        cta: cta ? [...cta.children].map(c => [c.tagName, c.innerText.replace(/\s+/g, ' ').trim(), c.getAttribute('href')]) : [],
                        inlineLink: !!sh.querySelector('.kv a.lk'), hist: !!sh.querySelector('.hist'),
                        closedBadge: (() => { const e = sh.querySelector('.dt-h .bd.x'); return e ? getComputedStyle(e).display !== 'none' && e.getBoundingClientRect().width > 0 : null; })(),
                        closeBtn: (() => { const e = sh.querySelector(':scope>.x'); return e ? getComputedStyle(e).display : null; })()}; }""")
                    x["contrast"] = pg.evaluate(CONTRAST_JS, PROBES_DET)
                    x["key"] = b["key"]
                    det[name] = x
                    sid = {"web_ey": "N-M4-detail-web-ey", "web_empty": "N-M4b-detail-web-empty", "web_menu": "detail-web-menu",
                           "g2b": "detail-g2b", "closed": "detail-closed"}[name]
                    if vname == "pc" and name == "web_ey":
                        sid = "N-P2-detail-web-ey"
                    if name in ("web_ey", "web_empty", "web_menu", "g2b") or vname == "m":
                        shot(pg, sid)
                    if vname == "m" and name in ("web_ey", "web_menu"):     # 시트 아래쪽(출처·버튼)
                        pg.evaluate("document.querySelector('#sheet .sheet').scrollTop = 1e5")
                        pg.wait_for_timeout(150)
                        shot(pg, sid + "-bottom")
                    pg.close()
                R["detail"] = det
                res["console_errors"] += ["%s-%s: %s" % (vname, scheme, e) for e in errs]
                ctx.close()
        br.close()
    srv.shutdown()

    # ── 판정 ──
    chk = {}
    V = res["views"]
    allv = list(V.values())
    chk["S-1"] = all(v["latest_ey"]["seg"] == ["EY 대상 %d" % want["ey"], "전체 %d" % want["all"]] and v["latest_ey"]["on"] == ["ey"]
                     and v["latest_ey"]["cards"] == want["ey"] and v["latest_ey"]["nx"] == 0 and v["latest_ey"]["segH"] == 48 for v in allv)
    chk["S-2"] = all(v["latest_ey"]["note"] == EY_NOTE and not v["latest_ey"]["noteClipped"] and v["latest_ey"]["noteH"] <= 22
                     and (v["latest_ey"]["noteBelowSeg"] if k.startswith("m-") else v["latest_ey"]["noteRightOfSeg"]) for k, v in V.items())
    chk["S-3"] = all(v["latest_all"]["cards"] == want["all"] and v["latest_all"]["nx"] == want["nx"] and v["latest_all"]["eyx"] == ["EY 비대상"]
                     and v["latest_all"]["eyxOnTarget"] == 0 and v["latest_all"]["dim"] for v in allv)
    chk["S-4"] = all(v["latest_ey"]["srcRow"] and v["latest_ey"]["srcLabels"] == ["전체", "나라장터", "홈페이지"]
                     and v["src_web"]["labels"] == ["홈페이지"] for v in allv)
    chk["S-5"] = all(v["org"]["sectors"] == sectors_present for v in allv)
    chk["S-6"] = all({org_names[o] for o in ey0} <= {n for n, t, op, col in v["org"]["off"] if t == "EY 대상 공고 없음"}
                     and all(col != v["org"]["onColor"] or op < 1 for n, t, op, col in v["org"]["off"]) for v in allv)
    chk["S-7"] = all(set(v["s7_keep"].values()) == {"all", None} and v["s7_keep"]["#/org"] == "all" and v["s7_keep"]["#/latest"] == "all"
                     and v["s7_keep"]["#/search?q=구축"] == "all" and v["s7_reload_on"] == "ey" and not any("ey" in k.lower() for k in v["s7_storage"]) for v in allv)
    chk["S-8"] = all(x["eyjAfterTitle"] and x["eyBadge"] in ("EY 대상", "EY 비대상") and x["eyReason"] and not x["eyNoteInSheet"]
                     for v in allv for x in v["detail"].values())
    e = [v["detail"]["web_empty"]["kv"] for v in allv]
    chk["S-9"] = all(k["마감"] == "마감일 미표시" and k["배정예산"] == "– | 공고문에 금액 없음" and k["담당부서"] == "미표시"
                     and k["마감 원문"] == "공고문·첨부에 표기 없음" and k["사업기간"] == "–" for k in e)
    chk["S-10"] = all(v["detail"]["web_ey"]["cta"] == [["A", "원문 보기 open_in_new", web_ok["url"]]]
                      and v["detail"]["web_menu"]["cta"] == [["A", "원문 보기 open_in_new", web_menu["url"]]]
                      and not v["detail"]["web_menu"]["inlineLink"] and web_menu["menu_path"] in v["detail"]["web_menu"]["kv"]["출처"]
                      and not v["detail"]["web_ey"]["hist"] and v["detail"]["g2b"]["hist"] for v in allv)
    chk["card_heights"] = all(v["latest_ey"]["heights"] == CARD_H[k.split("-")[0]] and v["latest_all"]["heights"] == CARD_H[k.split("-")[0]]
                              for k, v in V.items())
    chk["label_overlap_0"] = all(v["latest_ey"]["labelOverlap"] == 0 and not v["latest_ey"]["overflowX"] for v in allv)
    chk["closed_badge_in_sheet"] = all(v["detail"]["closed"]["closedBadge"] for v in allv)
    cons = {}
    for k, v in V.items():
        for grp in (v["latest_ey"]["contrast"], v["latest_all"]["contrast"]):
            for n, r in grp.items():
                cons.setdefault(n, {})[k] = r
        for x in v["detail"].values():
            for n, r in x["contrast"].items():
                if r is not None:
                    cons.setdefault(n, {})[k] = min(r, cons.get(n, {}).get(k, 99))
    res["contrast"] = cons
    chk["contrast_4_5"] = all(r is not None and r >= 4.5 for n, d_ in cons.items() if n not in EXISTING for r in d_.values())
    chk["console_errors_0"] = not res["console_errors"]
    res["checks"] = chk
    res["ok"] = all(chk.values())
    json.dump(res, open(os.path.join(a.out, "ey_check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"checks": chk, "contrast_min": {n: min(d_.values()) for n, d_ in cons.items()}, "want": want,
                      "ey0": res["ey0_orgs"], "console": res["console_errors"][:5]}, ensure_ascii=False, indent=1))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
