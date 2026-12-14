#!/usr/bin/env python3
"""v1.35 레이아웃·권한 점검 — 320px/360px(라이트·다크)에서 🧾 정산 탭과 채팅 댓글 UI.

로컬 index.html 을 실제 Chromium 으로 열고(firebase·RTDB 는 스텁) 잰다.
- 가로 오버플로 없음(#view-settle 안에서 .stScroll 밖으로 넘치는 요소 0)
- state.isOwner=false 이면 입력 폼 DOM 이 아예 없음(읽기 전용 배지)
- 댓글 모드에서 ＋「답할 비서」가 @all 이 아니라 원글 작성자로 고정
스크린샷은 work/shots/ 에 남긴다.

실행:  python3 tests/test_v135_layout.py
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

FIX = {
    "daily": {
        "d1": {"y": 2026, "m": 12, "date": "2026-12-01", "item": "택배비(출고)", "amt": 32000, "memo": "12월 1주 발주분", "ts": 1},
        "d2": {"y": 2026, "m": 12, "date": "2026-12-03", "item": "네이버 스마트스토어 판매수수료", "amt": 5000, "memo": "", "ts": 2},
        "d3": {"y": 2026, "m": 11, "date": "2026-11-20", "item": "사무용품·소모품비", "amt": 12000, "memo": "", "ts": 3},
    },
    "naver": {
        "n1": {"y": 2026, "m": 12, "due": "2026.12.12", "done": "2026.12.12", "sales": 100000, "fee": 10000, "settle": None, "method": "계좌이체", "ts": 1},
    },
    "coupang": {
        "c1": {"y": 2026, "m": 12, "kind": "합계", "period": "2026-12-01~2026-12-31", "sales": 63000, "fee": 6000, "final": 57000, "ts": 1},
    },
    "wittak": {
        "w1": {"y": 2026, "m": 12, "date": "2026-12-02", "product": "테스트 상품", "option": "기본", "qty": 2, "cost": 10000, "supply": 12000, "vat": 1200, "paid": 13000, "shipping": 3000, "ts": 1},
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

T_DENY_STUB = STUB.replace(
    "on: function(ev, cb){",
    "on: function(ev, cb, er){"
).replace(
    "setTimeout(function(){ cb({ val: function(){ return window.__settle[key] || null; } }); }, 0);",
    "setTimeout(function(){ if(er){ er({ code: 'PERMISSION_DENIED' }); } else { cb({ val: function(){ return null; } }); } }, 0);"
)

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
      out.viewRect = view ? view.getBoundingClientRect().width : 0;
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
      out.tables = document.querySelectorAll('#view-settle table.stt').length;
      return out;
    }""")


def main() -> int:
    env = dict(os.environ)
    env["LD_LIBRARY_PATH"] = LIB
    fails = []

    def render(page, owner=True, sub="summary"):
        page.evaluate("""(a) => {
          state.isOwner = a.owner;
          if (state.view !== 'settle') setView('settle');
          stSub = a.sub;
          settleRender();
        }""", {"owner": owner, "sub": sub})
        page.wait_for_timeout(150)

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
            render(page, True, "summary")
            m = measure(page)
            print(f"[{width}px {scheme}] doc={m['docScroll']} inner={m['innerWidth']} tables={m['tables']} bad={m['bad']}")
            if m["docScroll"] > m["innerWidth"] + 1:
                fails.append(f"{width}/{scheme}: 페이지 가로 스크롤 {m['docScroll']}>{m['innerWidth']}")
            if m["bad"]:
                fails.append(f"{width}/{scheme}: 오버플로 요소 {m['bad']}")
            page.screenshot(path=str(SHOTS / f"v135-settle-summary-{width}-{scheme}.png"))
            # 대장 — 일일상세입력 폼
            render(page, True, "daily")
            mo = measure(page)
            if mo["forms"] < 1:
                fails.append(f"{width}/{scheme}: 대장인데 일일입력 폼이 없음")
            page.screenshot(path=str(SHOTS / f"v135-settle-daily-{width}-{scheme}.png"))
            # 체크리스트 아코디언 (펼친 표 = 가장 넓은 표)
            page.evaluate("stOpen['ck'] = true; stOpen['ck:① 매입·원가'] = true; stOpen['master'] = true; stOpen['tax'] = true;")
            render(page, True, "summary")
            m2 = measure(page)
            if m2["docScroll"] > m2["innerWidth"] + 1 or m2["bad"]:
                fails.append(f"{width}/{scheme}: 표 오버플로 {m2['bad']} doc={m2['docScroll']}")
            page.evaluate("document.querySelector('#view-settle .stacc').scrollIntoView()")
            page.wait_for_timeout(150)
            page.screenshot(path=str(SHOTS / f"v135-settle-checklist-{width}-{scheme}.png"))
            page.evaluate("stOpen = {};")
            for sub in ("naver", "coupang", "wittak"):
                render(page, True, sub)
                mm = measure(page)
                if mm["docScroll"] > mm["innerWidth"] + 1 or mm["bad"]:
                    fails.append(f"{width}/{scheme}/{sub}: 오버플로 {mm['bad']} doc={mm['docScroll']}")
            page.screenshot(path=str(SHOTS / f"v135-settle-wittak-{width}-{scheme}.png"))
            # 세무일정 토글 버튼(대장) — 표 안에 HTML 조각이 살아 있어야 한다
            page.evaluate("stOpen['tax'] = true;")
            render(page, True, "summary")
            btn = page.evaluate("document.querySelectorAll('#view-settle .sttax[data-st-tax]').length")
            if btn < 1:
                fails.append(f"{width}/{scheme}: 세무일정 완료 버튼이 없음")
            # 일일 입력 저장 흐름 — RTDB 쓰기 내용 확인
            render(page, True, "daily")
            page.evaluate("""() => {
              const f = document.querySelector('#view-settle form[data-st=\"daily\"]');
              f.querySelector('[name=date]').value = '2026-12-10';
              f.querySelector('[name=item]').value = '택배비(출고)';
              f.querySelector('[name=item]').dispatchEvent(new Event('change', { bubbles: true }));
              f.querySelector('[name=amt]').value = '45,000';
              f.querySelector('[name=memo]').value = '테스트 저장';
              f.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
            }""")
            page.wait_for_timeout(300)
            w = page.evaluate("window.__writes.filter(x => x.path.indexOf('office/settle/daily') === 0).pop()")
            if not w or w["obj"].get("item") != "택배비(출고)" or w["obj"].get("amt") != 45000 \
               or w["obj"].get("m") != 12 or w["obj"].get("y") != 2026:
                fails.append(f"{width}/{scheme}: 일일 저장 내용 {w and w['obj']}")
            # 참여자 화면 — 입력 폼 DOM 자체가 없어야 한다
            render(page, False, "daily")
            m3 = measure(page)
            if m3["forms"] != 0:
                fails.append(f"{width}/{scheme}: 참여자 화면에 폼 {m3['forms']}개")
            if "읽기 전용" not in m3["perm"]:
                fails.append(f"{width}/{scheme}: 읽기 전용 배지 없음 ({m3['perm']})")
            page.evaluate("stOpen['tax'] = true;")
            render(page, False, "summary")
            if page.evaluate("document.querySelectorAll('#view-settle .sttax[data-st-tax]').length") != 0:
                fails.append(f"{width}/{scheme}: 참여자 화면에 세무일정 토글 버튼이 있음")
            page.screenshot(path=str(SHOTS / f"v135-settle-readonly-{width}-{scheme}.png"))
            # 채팅 댓글 모드 — ＋답할 비서가 원글 작성자로 고정
            page.evaluate("""() => { state.isOwner = true; setView('chat');
              startReply({ __key: 'm1', sid: 'orvia', name: '오르비아', text: '원글입니다' });
              renderSenders(); }""")
            page.wait_for_timeout(200)
            ps = page.evaluate("document.getElementById('psTargets').textContent")
            if "@all" in ps or "오르비아" not in ps:
                fails.append(f"{width}/{scheme}: 댓글 모드 답할 비서 = {ps[:60]}")
            page.evaluate("cancelReply();")
            if errors:
                fails.append(f"{width}/{scheme}: 페이지 오류 {errors[:2]}")
            ctx.close()
        # 권한 거부(PERMISSION_DENIED) 방어 — 앱이 죽지 않고 빈 양식 + 안내 + 내려받기가 살아 있어야 한다
        DENY = T_DENY_STUB
        ctx = browser.new_context(viewport={"width": 360, "height": 760})
        ctx.add_init_script(DENY)
        ctx.route(lambda url: ("gstatic" in url) or ("firebaseio" in url), lambda route: route.abort())
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(HTML.as_uri())
        page.wait_for_timeout(900)
        page.evaluate(HIDE)
        page.wait_for_timeout(900)
        page.evaluate(HIDE)
        render(page, True, "summary")
        page.wait_for_timeout(250)
        st = page.evaluate("""() => ({
          denied: stDenied, attached: stAttached,
          warn: (document.getElementById('stWarn') || {}).textContent || '',
          hidden: (document.getElementById('stWarn') || {}).hidden,
          accs: document.querySelectorAll('#view-settle .stacc').length,
          exp: document.querySelectorAll('#view-settle [data-st-export]').length,
          body: (document.getElementById('stBody') || {}).textContent || ''
        })""")
        if not st["denied"]:
            fails.append(f"권한거부: stDenied=false (attached={st['attached']})")
        if st["hidden"] or "권한 설정 대기 중" not in st["warn"]:
            fails.append(f"권한거부: 안내 문구 없음 ({st['warn'][:40]})")
        if st["accs"] < 3 or st["exp"] < 1:
            fails.append(f"권한거부: 아코디언/내려받기 버튼 {st['accs']}/{st['exp']}")
        if "정산 화면을 그리지 못했어요" in st["body"]:
            fails.append("권한거부: 화면 렌더 실패")
        if errs:
            fails.append(f"권한거부: 페이지 오류 {errs[:2]}")
        page.screenshot(path=str(SHOTS / "v135-settle-denied-360.png"))
        ctx.close()
        browser.close()
    print()
    if fails:
        for f in fails:
            print("✗", f)
        return 1
    print("✓ 320/360px 라이트·다크 레이아웃·권한 점검 통과")
    return 0


if __name__ == "__main__":
    sys.exit(main())
