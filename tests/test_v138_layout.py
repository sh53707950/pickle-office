#!/usr/bin/env python3
"""v1.38 레이아웃 점검 — ＋ 첨부 팝업(320px/360px).

※ v1.39에서 팝업을 컴팩트 버튼식으로 바꿔 스크롤 없이 한 화면에 들어가게 했습니다.
   그래서 이 파일의 「스크롤이 필요하다」를 전제로 한 점검 6건(내용 넘침·scrollTop·터치 스크롤)은
   지금 돌리면 실패하는 것이 정상입니다 — 그 동작은 tests/test_v139_layout.py 가 대체합니다.
   나머지(답할 비서 목록·touch-action·손잡이 드래그·멘션 강조)는 그대로 유효합니다.

로컬 index.html 을 실제 Chromium 으로 열고(firebase·RTDB 스텁) 잰다.
- 답할 비서 목록에 대장·부대장이 없다(대장 시점·참여자 시점 모두) — AI 비서만
- 팝업 메뉴가 세로로 스크롤된다(내용 높이 > 보이는 높이, scrollTop 이동, 마지막 항목까지 도달)
- touch-action: ps-sheet 는 pan-y, .ps-bar 는 none (아래로 닫기 유지)
- 상단 바를 아래로 끌면 닫힌다
- 말풍선 @대장·@부대장 멘션 강조는 그대로

실행:  python3 tests/test_v138_layout.py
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

# 실제 RTDB office/assistants (2026-12-15) 와 같은 모양
ASSISTANTS = {
    "orvia": {"name": "오르비아", "kind": "ai", "role": "총괄 비서", "order": 1, "emoji": "🟣", "room": "hall"},
    "iruvia": {"name": "이루비아", "kind": "ai", "role": "현장 비서", "order": 2, "emoji": "🔵", "room": "hall"},
    "elUAokTcojaNObfR0UfWyKHtcdY2": {"name": "대장", "kind": "human", "role": "대장", "order": 5, "emoji": "👑", "room": "hall"},
    "a1796302308787": {"name": "오르비아룸", "kind": "ai", "role": "사원", "order": 6, "emoji": "🟣", "room": "hall"},
    "55d2c71a41c9469105f5196215b2e99109bd389f99b308acbfaa60836cb20126": {"name": "부대장", "kind": "human", "role": "과장", "order": 6, "emoji": "👤", "room": "hall"},
    "c9a3541af494f67e74908d691eed3a7b88010924400f8c51cc223c8a7c564a15": {"name": "565", "kind": "ai", "role": "사원", "order": 7, "emoji": "👤", "room": "hall"},
    "0bcdeb99cf4651918209f8cde9fb4aa125bef79876acb3539a43796cced4e1fa": {"name": "뮤즈", "kind": "ai", "role": "사원", "order": 8, "emoji": "🤖", "room": "hall"},
}

STUB = r"""
(function(){
  function makeRef(path){
    var r = {
      path: path,
      on: function(ev, cb){ setTimeout(function(){ cb({ val: function(){ return null; } }); }, 0); return cb; },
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
"""

HIDE = """() => {
  try{ showBrowse = function(){}; }catch(e){}
  try{ openEntry = function(){}; }catch(e){}
  document.body.classList.remove('po-boot');
  document.body.classList.remove('browse-mode');
  var st = document.createElement('style');
  st.textContent = '#browse,#poSplash,#entry{display:none!important}';
  document.head.appendChild(st);
}"""

OPEN = """(a) => {
  state.isOwner = a.owner;
  state.isApproved = true;
  state.assistants = a.assistants;
  if(state.view !== 'chat'){ try{ setView('chat'); }catch(e){} }
  try{ closePlusSheet(); }catch(e){}
  openPlusSheet();
}"""

MEASURE = """() => {
  const out = {};
  const sheet = document.getElementById('psSheet');
  const bar = sheet.querySelector('.ps-bar');
  out.targets = [].map.call(document.querySelectorAll('#psTargets .ps-item[data-target]'),
    b => b.getAttribute('data-target'));
  out.labels = [].map.call(document.querySelectorAll('#psTargets .ps-item b'), b => b.textContent);
  out.open = document.getElementById('plusSheet').classList.contains('on');
  out.touchSheet = getComputedStyle(sheet).touchAction;
  out.touchBar = getComputedStyle(bar).touchAction;
  out.overflow = getComputedStyle(sheet).overflowY;
  out.clientH = sheet.clientHeight;
  out.scrollH = sheet.scrollHeight;
  out.maxH = getComputedStyle(sheet).maxHeight;
  const acts = [].map.call(document.querySelectorAll('#plusSheet .ps-item[data-act]'), b => b.getBoundingClientRect());
  out.actVisible = acts.filter(r => r.top >= 0 && r.bottom <= window.innerHeight + 1 && r.height > 0).length;
  out.actCount = acts.length;
  return out;
}"""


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
        for width in (320, 360):
            ctx = browser.new_context(viewport={"width": width, "height": 700}, color_scheme="dark",
                                      has_touch=True, is_mobile=True, device_scale_factor=2)
            ctx.add_init_script(STUB)
            ctx.route(lambda url: ("gstatic" in url) or ("firebaseio" in url), lambda route: route.abort())
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(HTML.as_uri())
            page.wait_for_timeout(900)
            page.evaluate(HIDE)
            page.wait_for_timeout(900)
            page.evaluate(HIDE)

            # ── 대장 시점
            page.evaluate(OPEN, {"owner": True, "assistants": ASSISTANTS})
            page.wait_for_timeout(300)
            m = page.evaluate(MEASURE)
            print(f"[{width}px] targets={m['targets']} labels={m['labels']}")
            print(f"[{width}px] touch(sheet)={m['touchSheet']} touch(.ps-bar)={m['touchBar']} overflow={m['overflow']} "
                  f"clientH={m['clientH']} scrollH={m['scrollH']} maxH={m['maxH']} actVisible={m['actVisible']}/{m['actCount']}")
            if not m["open"]:
                bad(f"{width}: ＋ 팝업이 열리지 않음")
            if any(t in ("@대장", "@부대장") for t in m["targets"]):
                bad(f"{width}: 대장·부대장이 목록에 남음 {m['targets']}")
            if any(l.strip() in ("대장만", "부대장만") for l in m["labels"]):
                bad(f"{width}: 대장·부대장 버튼 라벨 남음 {m['labels']}")
            else:
                ok(f"{width}: 답할 비서 목록에 대장·부대장 없음")
            if "@all" not in m["targets"]:
                bad(f"{width}: @all 이 목록에 없음")
            for nm in ("@오르비아", "@이루비아", "@오르비아룸", "@565", "@뮤즈"):
                if nm not in m["targets"]:
                    bad(f"{width}: AI 비서 {nm} 누락 {m['targets']}")
            if m["touchSheet"] != "pan-y":
                bad(f"{width}: ps-sheet touch-action={m['touchSheet']} (pan-y 기대)")
            else:
                ok(f"{width}: ps-sheet touch-action=pan-y")
            if m["touchBar"] != "none":
                bad(f"{width}: .ps-bar touch-action={m['touchBar']} (none 기대 — 아래로 닫기)")
            if m["scrollH"] <= m["clientH"]:
                bad(f"{width}: 팝업 내용이 넘치지 않아 스크롤 검증 불가 (scrollH={m['scrollH']} clientH={m['clientH']})")
            else:
                ok(f"{width}: 내용({m['scrollH']}px) > 보이는 높이({m['clientH']}px) — 스크롤 가능")

            # 실제로 스크롤되는지 (스크롤 후 맨 끝 항목이 화면에 들어오는지)
            scrolled = page.evaluate("""() => {
              const s = document.getElementById('psSheet');
              s.scrollTop = s.scrollHeight;
              return { top: s.scrollTop, max: s.scrollHeight - s.clientHeight };
            }""")
            page.wait_for_timeout(120)
            m2 = page.evaluate(MEASURE)
            print(f"[{width}px] scrollTop={scrolled['top']} (max {scrolled['max']}) actVisible={m2['actVisible']}/{m2['actCount']}")
            if scrolled["top"] <= 0:
                bad(f"{width}: scrollTop 이 0 그대로 — 스크롤 안 됨")
            else:
                ok(f"{width}: 프로그램 스크롤 동작 (scrollTop={scrolled['top']}px)")
            if m2["actVisible"] != m2["actCount"]:
                bad(f"{width}: 스크롤해도 첨부 버튼이 다 보이지 않음 {m2['actVisible']}/{m2['actCount']}")
            else:
                ok(f"{width}: 스크롤 후 카메라·사진·파일 버튼 모두 보임")

            # 손가락(터치) 스크롤 — CDP 로 실제 터치 제스처를 보낸다
            page.evaluate("() => { const s = document.getElementById('psSheet'); s.scrollTop = 0; }")
            page.wait_for_timeout(80)
            box = page.evaluate("""() => { const s = document.getElementById('psSheet'); const r = s.getBoundingClientRect();
              return { x: r.left + r.width / 2, y: r.top + Math.min(90, r.height / 3) }; }""")
            cdp = ctx.new_cdp_session(page)
            cdp.send("Input.dispatchTouchEvent", {"type": "touchStart",
                                                  "touchPoints": [{"x": box["x"], "y": box["y"] + 120}]})
            for i in range(1, 9):
                cdp.send("Input.dispatchTouchEvent", {"type": "touchMove",
                                                      "touchPoints": [{"x": box["x"], "y": box["y"] + 120 - i * 28}]})
            cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            page.wait_for_timeout(400)
            touch_top = page.evaluate("() => document.getElementById('psSheet').scrollTop")
            print(f"[{width}px] touch scroll → scrollTop={touch_top}")
            if touch_top <= 0:
                bad(f"{width}: 터치 스크롤로 움직이지 않음 (scrollTop={touch_top})")
            else:
                ok(f"{width}: 터치 스크롤 동작 (scrollTop={touch_top}px)")

            page.screenshot(path=str(SHOTS / f"v138-plus-{width}.png"))

            # ── 상단 바를 아래로 끌면 닫힘(기존 동작 유지)
            page.evaluate("() => { const s = document.getElementById('psSheet'); s.scrollTop = 0; }")
            bar = page.evaluate("""() => { const b = document.querySelector('#psSheet .ps-bar').getBoundingClientRect();
              return { x: b.left + b.width / 2, y: b.top + b.height / 2 }; }""")
            page.mouse.move(bar["x"], bar["y"])
            page.mouse.down()
            for i in range(1, 8):
                page.mouse.move(bar["x"], bar["y"] + i * 20)
            page.mouse.up()
            page.wait_for_timeout(400)
            closed = page.evaluate("() => !document.getElementById('plusSheet').classList.contains('on')")
            if closed:
                ok(f"{width}: 상단 바 드래그로 닫힘 유지")
            else:
                bad(f"{width}: 상단 바를 끌어도 닫히지 않음")

            # ── 참여자(부대장) 시점: 대장·부대장 모두 없고, 자기 자신도 없음
            page.evaluate(OPEN, {"owner": False, "assistants": ASSISTANTS})
            page.evaluate("() => { try{ state.selfProfile = { id:'55d2', name:'부대장', emoji:'👤', role:'과장' }; }catch(e){} }")
            page.evaluate("() => { openPlusSheet(); }")
            page.wait_for_timeout(250)
            m3 = page.evaluate(MEASURE)
            print(f"[{width}px 참여자] targets={m3['targets']}")
            if any(t in ("@대장", "@부대장") for t in m3["targets"]):
                bad(f"{width} 참여자: 대장·부대장이 목록에 남음 {m3['targets']}")
            else:
                ok(f"{width} 참여자: 답할 비서 목록에 대장·부대장 없음")

            # ── 말풍선 @대장·@부대장 강조는 유지
            hl = page.evaluate("""() => {
              const a = highlightMentions('@대장 확인 부탁드립니다 @부대장 @오르비아');
              return a;
            }""")
            if hl.count('class="ment"') >= 3:
                ok(f"{width}: @대장·@부대장·@오르비아 멘션 강조 유지 ({hl.count('class=\"ment\"')}건)")
            else:
                bad(f"{width}: 멘션 강조 깨짐 → {hl[:200]}")
            if any("SyntaxError" in e for e in errors):
                bad(f"{width}: 페이지 JS 오류 {errors[:2]}")
            print()
            ctx.close()
        browser.close()

    print()
    if fails:
        print(f"FAILED {len(fails)}")
        for f in fails:
            print(" - " + f)
        return 1
    print("ALL v1.38 layout checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
