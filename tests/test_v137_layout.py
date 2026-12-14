#!/usr/bin/env python3
"""v1.37 레이아웃·권한 점검 — 320px/360px × 라이트·다크.

로컬 index.html 을 실제 Chromium 으로 열고(firebase·RTDB 스텁) 잰다.
- 종합 탭: KPI 5장 · 월별 차트(1~4월 '자료 없음', 5월 적자) · 선택 월 상세 · 대분류 11개 막대
- 가로 오버플로 0 (#view-settle 안에서 .stScroll/.stsub 밖으로 넘치는 요소 없음)
- 승인 참여자(state.isApproved=true): 입력 폼 4종이 보이고, 남의 줄 삭제 버튼은 없다
- 대장: 삭제 버튼 전부 보인다
스크린샷은 work/shots/ 에 남긴다.

실행:  python3 tests/test_v137_layout.py
"""
import json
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

# 1~4월 자료 없음 · 5월 적자 · 6월 흑자 · 12월 지출만
FIX = {
    "daily": {
        "d1": {"y": 2026, "m": 5, "date": "2026-05-02", "item": "상품 매입비(사입비)", "amt": 600000, "by": "참여자", "byUid": "u1", "ts": 1762000000000},
        "d2": {"y": 2026, "m": 5, "date": "2026-05-03", "item": "네이버 스마트스토어 판매수수료", "amt": 10000, "by": "다른 사람", "byUid": "u2", "ts": 1762000100000},
        "d3": {"y": 2026, "m": 6, "date": "2026-06-02", "item": "택배비(출고)", "amt": 30000, "by": "참여자", "byUid": "u1", "ts": 1762000200000},
        "d4": {"y": 2026, "m": 12, "date": "2026-12-01", "item": "사무용품·소모품비", "amt": 4000, "by": "원본 엑셀", "ts": 1762000300000},
    },
    "naver": {
        "n1": {"y": 2026, "m": 5, "due": "2026.05.12", "done": "2026.05.12", "sales": 52000, "fee": 5000, "settle": None, "by": "참여자", "byUid": "u1", "ts": 1762000400000},
        "n2": {"y": 2026, "m": 6, "due": "2026.06.12", "done": "2026.06.12", "sales": 1000000, "fee": 100000, "settle": None, "by": "다른 사람", "byUid": "u2", "ts": 1762000500000},
    },
    "coupang": {
        "c1": {"y": 2026, "m": 6, "kind": "<합계>", "period": "2026-06-01~2026-06-30", "sales": 50000, "fee": 5000, "final": 45000, "by": "참여자", "byUid": "u1", "ts": 1762000600000},
    },
    "wittak": {
        "w1": {"y": 2026, "m": 6, "date": "2026-06-13", "product": "테스트 상품", "option": "L", "qty": 2, "cost": 10800,
               "supply": 12547, "vat": 1253, "paid": 13800, "shipping": 3000, "receiver": "홍길동", "by": "참여자", "byUid": "u1", "ts": 1762000700000},
    },
    "tax_cal": {"2026": {"0": True}},
    "meta": {"year": 2026, "updatedAt": 1},
}

STUB = r"""
(function(){
  window.__settle = %s;
  window.__writes = [];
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
      push: function(obj){ window.__writes.push({ path: path, obj: obj }); var p = Promise.resolve({ key: '-K1' }); p.key = '-K1'; return p; },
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
  window.__db = { ref: makeRef };
  window.firebase = {
    initializeApp: function(){},
    database: function(){ return window.__db; },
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
""" % json.dumps(FIX, ensure_ascii=False)

HIDE = """() => {
  try{ showBrowse = function(){}; }catch(e){}
  try{ openEntry = function(){}; }catch(e){}
  document.body.classList.remove('po-boot');
  document.body.classList.remove('browse-mode');
  var st = document.createElement('style');
  st.textContent = '#browse,#poSplash,#entry{display:none!important}';
  document.head.appendChild(st);
}"""


def measure(page):
    return page.evaluate("""() => {
      const out = {};
      out.innerWidth = window.innerWidth;
      out.docScroll = document.documentElement.scrollWidth;
      const view = document.getElementById('view-settle');
      const bad = [];
      (view ? view.querySelectorAll('*') : []).forEach(el => {
        const r = el.getBoundingClientRect();
        if (r.width === 0 && r.height === 0) return;
        if (r.right > window.innerWidth + 1 || r.left < -1) {
          if (!el.closest('.stScroll') && !el.closest('.stsub')) bad.push((el.className || el.tagName) + '@' + Math.round(r.right));
        }
      });
      out.bad = bad.slice(0, 8);
      out.forms = document.querySelectorAll('#view-settle form[data-st]').length;
      out.perm = (document.getElementById('stPerm') || {}).textContent || '';
      out.kpis = document.querySelectorAll('#view-settle .stkpi').length;
      out.cols = document.querySelectorAll('#view-settle .stchcol').length;
      out.none = document.querySelectorAll('#view-settle .stchcol.none').length;
      out.neg = document.querySelectorAll('#view-settle .stchnet.neg').length;
      out.cats = document.querySelectorAll('#view-settle .stcb').length;
      out.dels = document.querySelectorAll('#view-settle .stdel').length;
      out.detail = (document.querySelector('#view-settle .stchdet') || {}).textContent || '';
      out.sum = (document.querySelector('#view-settle .stcbsum') || {}).textContent || '';
      out.monthrow = (document.querySelector('#view-settle .stmonthsum') || {}).textContent || '';
      out.chan = (document.querySelector('#view-settle .stchlg') || {}).textContent || '';
      return out;
    }""")


def main() -> int:
    env = dict(os.environ)
    env["LD_LIBRARY_PATH"] = LIB
    fails = []

    def render(page, owner=True, approved=False, sub="summary"):
        page.evaluate("""(a) => {
          state.isOwner = a.owner;
          state.isApproved = a.approved;
          state.user = { uid: 'u1' };
          if (state.view !== 'settle') setView('settle');
          stSub = a.sub;
          settleRender();
        }""", {"owner": owner, "approved": approved, "sub": sub})
        page.wait_for_timeout(160)

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=EXE, args=["--no-sandbox"], env=env)
        for width, scheme in [(320, "light"), (320, "dark"), (360, "light"), (360, "dark")]:
            ctx = browser.new_context(viewport={"width": width, "height": 760}, color_scheme=scheme)
            ctx.add_init_script(STUB)
            ctx.route(lambda url: ("gstatic" in url) or ("firebaseio" in url), lambda route: route.abort())
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(HTML.as_uri())
            page.wait_for_timeout(900)
            page.evaluate(HIDE)
            page.wait_for_timeout(1200)
            page.evaluate(HIDE)

            # 종합 (대장)
            render(page, True, True, "summary")
            m = measure(page)
            print(f"[{width}px {scheme}] doc={m['docScroll']} inner={m['innerWidth']} KPI={m['kpis']} cols={m['cols']} none={m['none']} neg={m['neg']} cats={m['cats']} bad={m['bad']}")
            if m["docScroll"] > m["innerWidth"] + 1:
                fails.append(f"{width}/{scheme}: 페이지 가로 스크롤 {m['docScroll']}>{m['innerWidth']}")
            if m["bad"]:
                fails.append(f"{width}/{scheme}: 오버플로 요소 {m['bad']}")
            if m["kpis"] != 5:
                fails.append(f"{width}/{scheme}: KPI 카드 {m['kpis']}장")
            if m["cols"] != 12:
                fails.append(f"{width}/{scheme}: 차트 칸 {m['cols']}")
            if m["none"] != 9:
                fails.append(f"{width}/{scheme}: '자료 없음' 달 {m['none']} (1~4월·7~11월 9개 기대)")
            if m["neg"] < 2:
                fails.append(f"{width}/{scheme}: 적자 달 배지 {m['neg']} (5·12월)")
            if m["cats"] != 11:
                fails.append(f"{width}/{scheme}: 대분류 막대 {m['cats']}")
            if "일치" not in m["sum"]:
                fails.append(f"{width}/{scheme}: 대분류 합계 불일치 문구 ({m['sum'][:60]})")
            if "최고 매출월" not in m["monthrow"] or "자료 없는 달" not in m["monthrow"]:
                fails.append(f"{width}/{scheme}: 월 요약 한 줄 없음 ({m['monthrow'][:60]})")
            if "선택한 달" not in m["detail"]:
                fails.append(f"{width}/{scheme}: 선택 월 상세 없음")
            if m["perm"] != "대장 · 전체 관리":
                fails.append(f"{width}/{scheme}: 대장 배지 {m['perm']}")
            page.screenshot(path=str(SHOTS / f"v137-summary-{width}-{scheme}.png"))

            # 차트에서 5월(적자) 선택 → 상세 수치 줄
            page.evaluate("() => { const b = document.querySelector('.stchcol[data-st-monthsel=\"5\"]'); if(b) b.click(); }")
            page.wait_for_timeout(200)
            m5 = measure(page)
            if "5월" not in m5["detail"] or "−" not in m5["detail"] and "-" not in m5["detail"]:
                fails.append(f"{width}/{scheme}: 5월 상세 {m5['detail'][:80]}")
            if "적자" in m5["detail"]:
                pass
            page.screenshot(path=str(SHOTS / f"v137-summary-month5-{width}-{scheme}.png"))

            # 승인 참여자 — 폼 4종, 남의 줄(u2) 삭제 버튼 없음
            total_own = 0
            for sub, keys in (("daily", ["d1", "d3", "d4"]), ("naver", ["n1"]), ("coupang", ["c1"]), ("wittak", ["w1"])):
                render(page, False, True, sub)
                mm = measure(page)
                if mm["forms"] < 1:
                    fails.append(f"{width}/{scheme}/{sub}: 승인 참여자인데 입력 폼 없음")
                if mm["perm"] != "전원 입력 가능 (본인 줄 삭제)":
                    fails.append(f"{width}/{scheme}/{sub}: 참여자 배지 {mm['perm']}")
                if mm["dels"] > len(keys):
                    fails.append(f"{width}/{scheme}/{sub}: 삭제 버튼 {mm['dels']}개(내 줄 {len(keys)}개 초과 — 남의 줄 노출)")
                if mm["docScroll"] > mm["innerWidth"] + 1 or mm["bad"]:
                    fails.append(f"{width}/{scheme}/{sub}: 오버플로 {mm['bad']} doc={mm['docScroll']}")
                total_own += mm["dels"]
            if page.evaluate("""() => document.querySelectorAll('#view-settle .strow .stby').length""") < 1:
                fails.append(f"{width}/{scheme}: 입력자·시각 표시 없음")
            page.screenshot(path=str(SHOTS / f"v137-member-wittak-{width}-{scheme}.png"))

            # 대장 — 삭제 버튼은 그 줄 전부
            render(page, True, True, "daily")
            md = measure(page)
            if md["dels"] != 4:
                fails.append(f"{width}/{scheme}: 대장 삭제 버튼 {md['dels']} (일일 4줄 기대)")
            page.screenshot(path=str(SHOTS / f"v137-owner-daily-{width}-{scheme}.png"))

            # 표를 펼친 상태(가장 넓은 표) — 오버플로 재확인
            page.evaluate("stOpen['ck'] = true; stOpen['ck:① 매입·원가'] = true; stOpen['master'] = true; stOpen['tax'] = true;")
            render(page, True, True, "summary")
            m2 = measure(page)
            if m2["docScroll"] > m2["innerWidth"] + 1 or m2["bad"]:
                fails.append(f"{width}/{scheme}: 표 오버플로 {m2['bad']} doc={m2['docScroll']}")
            page.evaluate("stOpen = {};")
            if errors:
                fails.append(f"{width}/{scheme}: 페이지 오류 {errors[:2]}")
            ctx.close()
        browser.close()
    print()
    if fails:
        for f in fails:
            print("✗", f)
        return 1
    print("✓ 320/360px 라이트·다크 — v1.37 종합 KPI·차트·대분류·권한 점검 통과")
    return 0


if __name__ == "__main__":
    sys.exit(main())
