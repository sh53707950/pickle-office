#!/usr/bin/env python3
"""v1.40 레이아웃 점검 — 정산 종합 탭 네이버·쿠팡 분리(320px/360px · 라이트/다크).

로컬 index.html 을 실제 Chromium 으로 열고(firebase·RTDB 스텁) 잰다.
- 1~12월 표 2단 그룹 헤더: sticky 는 「월」 한 칸만, 2행 첫 칸은 static, 가로로 밀어도 「월」이 제자리
- 320px 에서 금액이 말줄임·넘침 없이 보인다(KPI·채널 카드·목록 금액)
- 채널 카드 2장이 400px 이하에서 1열로 쌓이고 금액이 잘리지 않는다
- 수익=파랑 / 지출·적자=빨강 이 실제 색으로 칠해지고, 카드 배경 대비 AA(4.5:1) 이상
- 적자에 「적자」 글자 라벨이 함께 보인다 / 가로 스크롤·JS 오류 없음

실행:  python3 tests/test_v140_layout.py
"""
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "index.html").resolve()
SHOTS = ROOT.parent.parent / "work" / "shots"
SHOTS.mkdir(parents=True, exist_ok=True)

LIB = "/workspace/tmp/syslibs2/root/usr/lib/x86_64-linux-gnu:/workspace/tmp/syslibs/root/usr/lib/x86_64-linux-gnu"
EXE = "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome"

# 큰 금액으로 320px 잘림을 재 본다(실제 장부 금액 아님 — 시험용 값)
FIX = {
    "daily": {
        "d1": {"y": 2026, "m": 5, "date": "2026-05-02", "item": "상품 매입비(사입비)", "amt": 98765432, "by": "참여자", "byUid": "u1", "ts": 1762000000000},
        "d2": {"y": 2026, "m": 6, "date": "2026-06-30", "item": "택배비(출고)", "amt": 1234567, "by": "참여자", "byUid": "u1", "ts": 1762000100000},
        "d3": {"y": 2026, "m": 7, "date": "2026-07-01", "item": "택배비(출고)", "amt": 7654321, "by": "대장", "byUid": "me", "ts": 1762000200000},
        "d4": {"y": 2026, "m": 12, "date": "2026-12-01", "item": "사무용품·소모품비", "amt": 43210, "by": "원본 엑셀", "ts": 1762000300000},
    },
    "naver": {
        "n1": {"y": 2026, "m": 5, "due": "2026.05.31", "done": "2026.05.31", "sales": 12345678, "fee": 1234567, "settle": None, "by": "참여자", "byUid": "u1", "ts": 1762000400000},
        "n2": {"y": 2026, "m": 6, "due": "2026.06.30", "done": "2026.06.30", "sales": 98765432, "fee": 9876543, "settle": None, "by": "다른 사람", "byUid": "u2", "ts": 1762000500000},
        "n3": {"y": 2026, "m": 7, "due": "2026.07.31", "done": "2026.07.31", "sales": 23456789, "fee": 2345678, "settle": None, "by": "참여자", "byUid": "u1", "ts": 1762000600000},
    },
    "coupang": {
        "c1": {"y": 2026, "m": 6, "kind": "판매액", "period": "2026-06-01~2026-06-30", "sales": 45678901, "fee": 4567890, "final": 41111011, "by": "참여자", "byUid": "u1", "ts": 1762000700000},
        "c2": {"y": 2026, "m": 6, "kind": "<합계>", "period": "2026-06-01~2026-06-30", "sales": 45678901, "fee": 4567890, "final": 41111011, "by": "참여자", "byUid": "u1", "ts": 1762000800000},
        "c3": {"y": 2026, "m": 7, "kind": "<합계>", "period": "2026-07-01~2026-07-31", "sales": 23456789, "fee": 2345678, "final": 21111111, "by": "참여자", "byUid": "u1", "ts": 1762000900000},
    },
    "wittak": {
        "w1": {"y": 2026, "m": 6, "date": "2026-06-13", "product": "테스트 상품", "option": "L", "qty": 2,
               "cost": 10800, "supply": 12547, "vat": 1253, "paid": 987654, "shipping": 3000,
               "receiver": "홍길동", "by": "참여자", "byUid": "u1", "ts": 1762001000000},
    },
    "tax_cal": {"2026": {"0": True}},
    "meta": {"year": 2026, "updatedAt": 1},
}

STUB = r"""
(function(){
  window.__settle = %s;
  function makeRef(path){
    var r = {
      path: path,
      on: function(ev, cb){
        var key = path.split('/').pop();
        setTimeout(function(){ cb({ val: function(){ return window.__settle[key] || null; } }); }, 0);
        return cb;
      },
      off: function(){},
      once: function(){ return Promise.resolve({ val: function(){ return null; }, exists: function(){ return false; } }); },
      push: function(){ var p = Promise.resolve({ key: '-K1' }); p.key = '-K1'; return p; },
      set: function(){ return Promise.resolve(); },
      update: function(){ return Promise.resolve(); },
      remove: function(){ return Promise.resolve(); },
      child: function(k){ return makeRef(path + '/' + k); },
      limitToLast: function(){ return r; },
      orderByKey: function(){ return r; },
      endAt: function(){ return r; },
      startAt: function(){ return r; },
      orderByChild: function(){ return r; }
    };
    return r;
  }
  window.firebase = {
    initializeApp: function(){},
    database: function(){ return { ref: makeRef }; },
    auth: function(){
      return {
        onAuthStateChanged: function(cb){ setTimeout(function(){ cb(null); }, 0); },
        setPersistence: function(){ return Promise.resolve(); },
        signInWithPopup: function(){ return Promise.resolve(); },
        signOut: function(){ return Promise.resolve(); },
        signInAnonymously: function(){ return Promise.resolve({ user: null }); },
        onIdTokenChanged: function(cb){ setTimeout(function(){ cb(null); }, 0); },
        currentUser: null
      };
    }
  };
  firebase.database.ServerValue = { TIMESTAMP: 1 };
})();
""" % __import__("json").dumps(FIX, ensure_ascii=False)

HIDE = """() => {
  try{ showBrowse = function(){}; }catch(e){}
  try{ openEntry = function(){}; }catch(e){}
  document.body.classList.remove('po-boot');
  document.body.classList.remove('browse-mode');
  var st = document.createElement('style');
  st.textContent = '#browse,#poSplash,#entry{display:none!important}';
  document.head.appendChild(st);
}
"""

RENDER = """(sub) => {
  state.isOwner = true;
  state.isApproved = true;
  state.user = { uid: 'me' };
  if(state.view !== 'settle') setView('settle');
  stSub = sub;
  stMonth = 0;
  settleRender();
}
"""

MEASURE = r"""() => {
  const out = {};
  const view = document.getElementById('view-settle');
  out.innerWidth = window.innerWidth;
  out.docScroll = document.documentElement.scrollWidth;
  /* 넘치는 요소(표 스크롤 영역 안은 제외) */
  const bad = [];
  view.querySelectorAll('*').forEach(el => {
    const r = el.getBoundingClientRect();
    if(!r.width && !r.height) return;
    if(r.right > window.innerWidth + 1 || r.left < -1){
      if(!el.closest('.stScroll') && !el.closest('.stsub')) bad.push((el.className || el.tagName) + '@' + Math.round(r.right));
    }
  });
  out.bad = bad.slice(0, 8);

  /* 금액이 잘렸는지 — 표 스크롤 영역 밖의 금액 요소 */
  const money = [];
  view.querySelectorAll('.stkpiv, .stchanrow b, .stm, .sec .sub b').forEach(el => {
    if(el.closest('.stScroll')) return;
    money.push({ t: (el.textContent || '').trim(), sw: el.scrollWidth, cw: el.clientWidth,
                 ell: getComputedStyle(el).textOverflow,
                 r: Math.round(el.getBoundingClientRect().right) });
  });
  out.money = money;
  out.clipped = money.filter(m => m.sw > m.cw + 1).map(m => m.t);

  /* 채널 카드 */
  const chans = [].map.call(view.querySelectorAll('.stchans .stchan'), el => {
    const r = el.getBoundingClientRect();
    return { cls: el.className, t: Math.round(r.top), l: Math.round(r.left), w: Math.round(r.width),
             badge: (el.querySelector('.stcbadge') || {}).textContent || '',
             badgeColor: el.querySelector('.stcbadge') ? getComputedStyle(el.querySelector('.stcbadge')).color : '',
             rows: [].map.call(el.querySelectorAll('.stchanrow'), x => x.textContent.replace(/\s+/g, ' ').trim()),
             revColor: el.querySelector('.stchanrow b') ? getComputedStyle(el.querySelector('.stchanrow b')).color : '' };
  });
  out.chans = chans;
  out.chanRows = chans.length ? chans[0].rows.length : 0;

  /* 2단 머리글 — sticky 는 「월」 하나만 */
  const table = view.querySelector('table.stt');
  out.tableFound = !!table;
  const ths = table ? [].map.call(table.querySelectorAll('thead th'), th => {
    const cs = getComputedStyle(th);
    return { t: (th.textContent || '').trim(), pos: cs.position, z: cs.zIndex,
             left: Math.round(th.getBoundingClientRect().left),
             right: Math.round(th.getBoundingClientRect().right),
             bg: cs.backgroundColor, colspan: th.colSpan, rowspan: th.rowSpan,
             cls: th.className };
  }) : [];
  out.ths = ths;
  out.stickyHeads = ths.filter(x => x.pos === 'sticky').map(x => x.t);
  const r2 = table ? table.querySelector('thead tr:nth-child(2) th:first-child') : null;
  out.row2First = r2 ? { t: (r2.textContent || '').trim(), pos: getComputedStyle(r2).position } : null;
  out.tds = table ? (() => {
    const td = table.querySelector('tbody td');
    const cs = getComputedStyle(td);
    return { pos: cs.position, z: cs.zIndex, bg: cs.backgroundColor };
  })() : null;

  /* 색 */
  const pick = sel => { const el = view.querySelector(sel); return el ? getComputedStyle(el).color : null; };
  out.cRev = pick('.stkpiv.rev');
  out.cExp = pick('.stkpiv.exp');
  out.cBadgeN = pick('.stcbadge.naver');
  out.cBadgeC = pick('.stcbadge.coupang');
  const tRev = view.querySelector('table.stt tbody td .stnum.rev');
  const tExp = view.querySelector('table.stt tbody td .stnum.exp');
  out.tRev = tRev ? getComputedStyle(tRev).color : null;
  out.tExp = tExp ? getComputedStyle(tExp).color : null;
  out.dl = [].map.call(view.querySelectorAll('.std, .dl'), el => el.textContent.trim()).slice(0, 6);
  out.sum = (view.querySelector('.stcbsum') || {}).textContent || '';
  out.kpis = view.querySelectorAll('.stkpi').length;
  out.cols = view.querySelectorAll('.stchcol').length;
  out.legend = (view.querySelector('.stchlg') || {}).textContent || '';
  return out;
}
"""

CONTRAST = r"""(sel) => {
  function rgb(s){
    const m = String(s).match(/[\d.]+/g);
    if(!m) return null;
    if(m.length > 3 && Number(m[3]) === 0) return null;   /* 투명 배경은 건너뛴다 */
    return m.slice(0,3).map(Number);
  }
  function lum(c){ return c.map(v => { v/=255; return v<=0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4); })
                        .reduce((a,v,i) => a + v*[0.2126,0.7152,0.0722][i], 0); }
  function bgOf(el){
    let n = el;
    while(n && n !== document.documentElement){
      const b = rgb(getComputedStyle(n).backgroundColor);
      if(b) return b;
      n = n.parentElement;
    }
    return [255,255,255];
  }
  const out = [];
  document.querySelectorAll(sel).forEach(el => {
    const fg = rgb(getComputedStyle(el).color), bg = bgOf(el);
    if(!fg) return;
    const l1 = lum(fg), l2 = lum(bg);
    const r = (Math.max(l1,l2)+0.05)/(Math.min(l1,l2)+0.05);
    out.push({ t: (el.textContent||'').trim().slice(0, 24), fg: fg.join(','), bg: bg.join(','), r: Math.round(r*100)/100 });
  });
  return out;
}
"""

HSCROLL = r"""() => {
  const wrap = document.querySelector('#view-settle .stScroll');
  const table = wrap.querySelector('table.stt');
  const before = table.querySelector('thead tr:nth-child(1) th:first-child').getBoundingClientRect();
  wrap.scrollLeft = 220;
  const after = table.querySelector('thead tr:nth-child(1) th:first-child').getBoundingClientRect();
  const sub = table.querySelector('thead tr:nth-child(2) th:first-child').getBoundingClientRect();
  const td = table.querySelector('tbody td:first-child').getBoundingClientRect();
  const wrapRect = wrap.getBoundingClientRect();
  return { left0: Math.round(before.left), left1: Math.round(after.left),
           wrapLeft: Math.round(wrapRect.left), scrollLeft: wrap.scrollLeft,
           subLeft: Math.round(sub.left), subRight: Math.round(sub.right),
           tdLeft: Math.round(td.left),
           stickyRight: Math.round(after.right) };
}
"""


def main() -> int:
    env = dict(os.environ)
    env["LD_LIBRARY_PATH"] = LIB
    fails = []

    def bad(msg):
        fails.append(msg)
        print("FAIL " + msg)

    def ok(msg):
        print("PASS " + msg)

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=EXE, args=["--no-sandbox"], env=env)
        for width, scheme in ((320, "light"), (320, "dark"), (360, "light"), (360, "dark")):
            tag = f"{width}px·{scheme}"
            ctx = browser.new_context(viewport={"width": width, "height": 780}, color_scheme=scheme,
                                      has_touch=True, is_mobile=True, device_scale_factor=2)
            ctx.add_init_script(STUB)
            ctx.route(lambda url: ("gstatic" in url) or ("firebaseio" in url), lambda route: route.abort())
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            cons = []
            page.on("console", lambda msg: cons.append(msg.text) if msg.type == "error" else None)
            page.goto(HTML.as_uri())
            page.wait_for_timeout(900)
            page.evaluate(HIDE)
            page.wait_for_timeout(1200)
            page.evaluate(HIDE)
            page.evaluate(RENDER, "summary")
            page.wait_for_timeout(350)
            m = page.evaluate(MEASURE)
            print(f"[{tag}] doc={m['docScroll']}/{m['innerWidth']} KPI={m['kpis']} cols={m['cols']} "
                  f"sticky={m['stickyHeads']} clipped={m['clipped'][:3]}")

            # 0) 오류·가로 넘침
            if m["docScroll"] > m["innerWidth"] + 1:
                bad(f"{tag}: 페이지 가로 스크롤 {m['docScroll']}>{m['innerWidth']}")
            else:
                ok(f"{tag}: 페이지 가로 넘침 없음")
            if m["bad"]:
                bad(f"{tag}: 뷰포트 밖으로 나간 요소 {m['bad']}")
            else:
                ok(f"{tag}: 표 스크롤 영역 밖 요소가 화면 안에 있음")

            # 1) sticky — 「월」 하나만
            if m["stickyHeads"] != ["월"]:
                bad(f"{tag}: sticky 머리글이 {m['stickyHeads']} (「월」 하나여야 함)")
            else:
                ok(f"{tag}: sticky 머리글은 「월」 하나")
            r2 = m["row2First"]
            if not r2 or r2["pos"] != "static" or r2["t"] != "매출":
                bad(f"{tag}: 2행 첫 칸이 static 이 아님 {r2}")
            else:
                ok(f"{tag}: 2행 첫 칸({r2['t']})은 static — 「월」을 덮지 않음")
            if not m["tds"] or m["tds"]["pos"] != "sticky" or m["tds"]["z"] != "2":
                bad(f"{tag}: 본문 첫 칸 sticky/z-index {m['tds']}")
            else:
                ok(f"{tag}: 본문 첫 칸 sticky z-index 2")

            # 2) 그룹 헤더 구성
            grp = [x for x in m["ths"] if "grp" in (x["cls"] or "")]
            names = [(g["t"], g["colspan"], g["bg"]) for g in grp]
            if [g["t"] for g in grp] != ["네이버", "쿠팡"] or [g["colspan"] for g in grp] != [3, 3]:
                bad(f"{tag}: 2단 그룹 헤더 구성 {names}")
            else:
                ok(f"{tag}: 2단 그룹 헤더 네이버 3열 / 쿠팡 3열")
            for g in grp:
                if "rgba" in g["bg"] and not g["bg"].endswith(", 1)"):
                    bad(f"{tag}: {g['t']} 그룹 헤더 배경이 반투명({g['bg']}) — 스크롤 시 숫자가 비침")
            if all(("rgb" in g["bg"]) for g in grp):
                ok(f"{tag}: 그룹 헤더 배경 불투명 {[g['bg'] for g in grp]}")

            # 3) 금액 잘림 없음
            if m["clipped"]:
                bad(f"{tag}: 금액이 잘린 요소 {m['clipped']}")
            else:
                ok(f"{tag}: 금액 잘림 없음 (KPI·채널 카드·목록 {len(m['money'])}곳)")
            ell = [x for x in m["money"] if x["ell"] == "ellipsis"]
            if ell:
                bad(f"{tag}: 말줄임(ellipsis) 금액 {[x['t'] for x in ell][:3]}")
            else:
                ok(f"{tag}: 금액에 말줄임 규칙 없음")

            # 4) 채널 카드 — 1열 스택
            if len(m["chans"]) != 2:
                bad(f"{tag}: 채널 카드 {len(m['chans'])}장 (2장 기대)")
            else:
                a, b = m["chans"]
                if a["l"] != b["l"] or b["t"] <= a["t"]:
                    bad(f"{tag}: 채널 카드가 1열로 쌓이지 않음 {[(c['l'], c['t']) for c in m['chans']]}")
                elif a["w"] < width * 0.8:
                    bad(f"{tag}: 채널 카드 폭 {a['w']}px")
                else:
                    ok(f"{tag}: 채널 카드 2장 1열 스택(폭 {a['w']}px) — {a['badge']} / {b['badge']}")
                if m["chanRows"] != 3:
                    bad(f"{tag}: 채널 카드 줄 {m['chanRows']}개 (매출·정산·건수 3줄 기대)")
                else:
                    ok(f"{tag}: 채널 카드에 매출·정산·건수 3줄")
                if "일치" not in m["sum"] and "차이" not in m["sum"]:
                    bad(f"{tag}: 카드 합계 검증 배지 없음 ({m['sum'][:60]})")
                else:
                    ok(f"{tag}: 카드 합계 검증 배지 ({m['sum'][:70].strip()})")

            # 5) 색 — 수익 파랑 / 지출 빨강
            want = {"light": {"rev": "rgb(20, 83, 154)", "exp": "rgb(179, 59, 46)",
                              "naver": "rgb(31, 122, 80)", "coupang": "rgb(163, 74, 30)"},
                    "dark": {"rev": "rgb(111, 177, 255)", "exp": "rgb(240, 138, 126)",
                             "naver": "rgb(98, 208, 157)", "coupang": "rgb(255, 155, 122)"}}[scheme]
            got = {"rev": m["cRev"], "exp": m["cExp"], "naver": m["cBadgeN"], "coupang": m["cBadgeC"]}
            if got != want:
                bad(f"{tag}: 금액·배지 색 {got} ≠ {want}")
            else:
                ok(f"{tag}: 수익 파랑·지출 빨강·채널 배지 색 일치 {m['cRev']} / {m['cExp']}")
            if m["tRev"] != want["rev"] or m["tExp"] != want["exp"]:
                bad(f"{tag}: 표 안 금액 색 {m['tRev']} / {m['tExp']}")
            else:
                ok(f"{tag}: 1~12월 표 매출 파랑·수수료 빨강")

            # 6) 적자 라벨
            if not any("적자" in x for x in m["dl"]):
                bad(f"{tag}: 적자 라벨이 없음 {m['dl']}")
            else:
                ok(f"{tag}: 적자에 「적자」 라벨 병기 ({m['dl'][:3]})")

            # 7) 대비(AA 4.5:1)
            for sel, label in (('.stkpiv.rev', 'KPI 수익'), ('.stkpiv.exp', 'KPI 지출'),
                               ('.stchanrow b', '채널 카드 금액'), ('.stcbadge', '채널 배지'),
                               ('.stnum.rev', '표 매출'), ('.stnum.exp', '표 수수료')):
                rows = page.evaluate(CONTRAST, sel)
                if not rows:
                    bad(f"{tag}: {label} 요소 없음({sel})")
                    continue
                low = [r for r in rows if r["r"] < 4.5]
                if low:
                    bad(f"{tag}: {label} 대비 미달 {low[:2]}")
                else:
                    ok(f"{tag}: {label} 대비 {min(r['r'] for r in rows)}:1 (AA 통과)")

            # 8) 가로 스크롤 — 「월」 고정
            hs = page.evaluate(HSCROLL)
            if hs["scrollLeft"] < 100:
                bad(f"{tag}: 표 가로 스크롤이 되지 않음 {hs}")
            elif abs(hs["left1"] - hs["wrapLeft"]) > 2:
                bad(f"{tag}: 가로로 밀면 「월」이 따라감 {hs}")
            else:
                ok(f"{tag}: 가로로 밀어도 「월」이 왼쪽에 고정 ({hs['left0']}→{hs['left1']}, 래퍼 {hs['wrapLeft']})")
            if hs["subLeft"] >= hs["stickyRight"]:
                bad(f"{tag}: 2행 첫 칸이 「월」 뒤로 빠지지 않음 {hs}")
            else:
                ok(f"{tag}: 2행 첫 칸은 「월」 아래로 스크롤됨")
            page.evaluate("() => { document.querySelector('#view-settle .stScroll').scrollLeft = 0; }")

            page.screenshot(path=str(SHOTS / f"v140-summary-{width}-{scheme}.png"))
            page.evaluate("() => document.querySelector('#view-settle table.stt').scrollIntoView({block:'center'})")
            page.wait_for_timeout(150)
            page.screenshot(path=str(SHOTS / f"v140-table-{width}-{scheme}.png"))

            # 9) 목록 4곳 금액 색
            for sub in ("daily", "naver", "coupang", "wittak"):
                page.evaluate(RENDER, sub)
                page.wait_for_timeout(260)
                got2 = page.evaluate("""() => {
                  const rows = [...document.querySelectorAll('#view-settle .strow .stm')];
                  return rows.map(el => ({ t: el.textContent.trim(), c: getComputedStyle(el).color,
                                           cls: el.className, cx: el.scrollWidth, cw: el.clientWidth }));
                }""")
                if not got2:
                    bad(f"{tag}/{sub}: 목록 금액(.stm) 없음")
                    continue
                bad_c = [x for x in got2 if x["c"] not in (want["rev"], want["exp"])]
                if bad_c:
                    bad(f"{tag}/{sub}: 목록 금액 색 {bad_c[:2]}")
                elif any(x["cx"] > x["cw"] + 1 for x in got2):
                    bad(f"{tag}/{sub}: 목록 금액 잘림")
                else:
                    ok(f"{tag}/{sub}: 목록 금액 {got2[0]['t']} 색 정상({got2[0]['c']})")
                page.screenshot(path=str(SHOTS / f"v140-{sub}-{width}-{scheme}.png"))
            page.evaluate("() => { document.querySelector('#view-settle .stScroll').scrollLeft = 0; }")

            if errors:
                bad(f"{tag}: 페이지 JS 오류 {errors[:2]}")
            else:
                ok(f"{tag}: JS 오류 없음")
            # 콘솔 오류 — 스크립트/네트워크 로드 실패(스텁 환경)는 빼고 본다
            real = [c for c in cons if not any(k in c for k in
                    ("ERR_FAILED", "ERR_BLOCKED", "net::", "Failed to load resource", "firebase"))]
            if real:
                bad(f"{tag}: 콘솔 오류 {real[:2]}")
            else:
                ok(f"{tag}: 콘솔 오류 없음")
            print()
            ctx.close()
        browser.close()

    print()
    if fails:
        print(f"FAILED {len(fails)}")
        for f in fails:
            print(" - " + f)
        return 1
    print("ALL v1.40 layout checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
