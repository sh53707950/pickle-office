#!/usr/bin/env python3
"""v1.39 레이아웃 점검 — ＋ 첨부 팝업 버튼식 개편(320px/360px · 라이트/다크).

로컬 index.html 을 실제 Chromium 으로 열고(firebase·RTDB 스텁) 잰다.
- 팝업을 열면 스크롤 없이(내용 높이 ≤ 보이는 높이) 모든 버튼이 한 화면에 들어온다
- 답할 비서 버튼이 한 줄에 2~3개씩 그리드로 놓인다(@all + AI 비서 5명 = 6개)
- 첨부 3버튼(촬영·사진·동영상·파일)이 가로 한 줄에 나란히 있다
- 선택한 버튼(.on)이 색·테두리로 구분되고, 누르면 선택이 옮겨가고 팝업이 닫힌다
- 촬영·사진·파일 버튼을 누르면 각 입력(cameraInput·mediaInput·fileInput)이 열린다
- 상단 손잡이를 아래로 끌면 닫힌다 / 댓글 모드는 원글 작성자 고정 1버튼(한 줄 전체)
- 가로 스크롤 없음, 페이지 JS 오류 없음

실행:  python3 tests/test_v139_layout.py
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
  /* 파일 선택기는 실제 창을 열지 않고 호출만 기록한다 */
  window.__actClick = null;
  ['camera','media','file'].forEach(function(k){
    var el = document.getElementById(k + 'Input');
    if(el){ el.click = function(){ window.__actClick = k; }; }
  });
}
"""

OPEN = """(a) => {
  state.isOwner = a.owner;
  state.isApproved = true;
  state.assistants = a.assistants;
  try{ replyTarget = null; }catch(e){}
  if(state.view !== 'chat'){ try{ setView('chat'); }catch(e){} }
  try{ closePlusSheet(); }catch(e){}
  openPlusSheet();
}
"""

MEASURE = """() => {
  const out = {};
  const sheet = document.getElementById('psSheet');
  const wrap = document.getElementById('psTargets');
  const vh = window.innerHeight;
  out.open = document.getElementById('plusSheet').classList.contains('on');
  out.touchSheet = getComputedStyle(sheet).touchAction;
  out.touchBar = getComputedStyle(sheet.querySelector('.ps-bar')).touchAction;
  out.clientH = sheet.clientHeight;
  out.scrollH = sheet.scrollHeight;
  out.clientW = sheet.clientWidth;
  out.scrollW = sheet.scrollWidth;
  out.gridDisplay = getComputedStyle(wrap).display;
  out.targets = [].map.call(wrap.querySelectorAll('.ps-item[data-target]'),
    b => b.getAttribute('data-target'));
  const tb = [].map.call(wrap.querySelectorAll('.ps-item[data-target]'), b => {
    const r = b.getBoundingClientRect();
    return { t: Math.round(r.top), l: Math.round(r.left), w: Math.round(r.width), h: Math.round(r.height),
             on: b.classList.contains('on'), v: b.getAttribute('data-target') };
  });
  out.tbtn = tb;
  const rows = {};
  tb.forEach(b => { rows[b.t] = (rows[b.t] || 0) + 1; });
  out.rowCounts = Object.keys(rows).map(k => rows[k]);
  const ab = [].map.call(document.querySelectorAll('#psAttach .ps-item[data-act]'), b => {
    const r = b.getBoundingClientRect();
    return { t: Math.round(r.top), l: Math.round(r.left), w: Math.round(r.width), h: Math.round(r.height),
             act: b.getAttribute('data-act') };
  });
  out.abtn = ab;
  out.attachRows = ab.length ? new Set(ab.map(b => b.t)).size : 0;
  out.allInside = tb.concat(ab).every(b => b.t >= 0 && b.t + b.h <= vh + 1 && b.l >= -1 && b.l + b.w <= window.innerWidth + 1);
  out.sheetTop = Math.round(sheet.getBoundingClientRect().top);
  out.lastBottom = ab.length ? Math.round(Math.max.apply(null, ab.map(b => b.t + b.h))) : 0;
  /* 선택 강조가 실제로 보이는지: .on 과 아닌 버튼의 배경·테두리 비교 */
  const onB = wrap.querySelector('.ps-item.on');
  const offB = wrap.querySelector('.ps-item[data-target]:not(.on)');
  out.onBg = onB ? getComputedStyle(onB).backgroundColor : null;
  out.offBg = offB ? getComputedStyle(offB).backgroundColor : null;
  out.onBorder = onB ? getComputedStyle(onB).borderColor : null;
  out.offBorder = offB ? getComputedStyle(offB).borderColor : null;
  out.onCheck = onB ? getComputedStyle(onB.querySelector('.ps-ck')).opacity : null;
  out.offCheck = offB ? getComputedStyle(offB.querySelector('.ps-ck')).opacity : null;
  return out;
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
        for width, scheme in ((320, "dark"), (320, "light"), (360, "dark"), (360, "light")):
            tag = f"{width}px·{scheme}"
            ctx = browser.new_context(viewport={"width": width, "height": 700}, color_scheme=scheme,
                                      has_touch=True, is_mobile=True, device_scale_factor=2)
            ctx.add_init_script(STUB)
            ctx.route(lambda url: ("gstatic" in url) or ("firebaseio" in url), lambda route: route.abort())
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(HTML.as_uri())
            page.wait_for_timeout(900)
            page.evaluate(HIDE)
            page.wait_for_timeout(700)
            page.evaluate(HIDE)

            page.evaluate(OPEN, {"owner": True, "assistants": ASSISTANTS})
            page.wait_for_timeout(350)
            m = page.evaluate(MEASURE)
            print(f"[{tag}] targets={m['targets']} rows={m['rowCounts']} "
                  f"clientH={m['clientH']} scrollH={m['scrollH']} attachRows={m['attachRows']}")
            print(f"[{tag}] attach={[(b['act'], b['l'], b['w']) for b in m['abtn']]}")

            if not m["open"]:
                bad(f"{tag}: ＋ 팝업이 열리지 않음")
            # 1) 스크롤 없이 한 화면
            if m["scrollH"] > m["clientH"] + 1:
                bad(f"{tag}: 내용({m['scrollH']}px)이 보이는 높이({m['clientH']}px)를 넘어 스크롤이 필요함")
            else:
                ok(f"{tag}: 스크롤 없이 한 화면 (내용 {m['scrollH']}px ≤ {m['clientH']}px)")
            if not m["allInside"]:
                bad(f"{tag}: 화면 밖으로 나간 버튼이 있음 (sheetTop={m['sheetTop']} lastBottom={m['lastBottom']})")
            else:
                ok(f"{tag}: 모든 버튼이 화면 안에 있음 (마지막 버튼 아래끝 {m['lastBottom']}px)")
            if m["scrollW"] > m["clientW"] + 1:
                bad(f"{tag}: 가로 스크롤 발생 (scrollW={m['scrollW']} > clientW={m['clientW']})")
            else:
                ok(f"{tag}: 가로 넘침 없음")
            # 2) 답할 비서 그리드 — 한 줄에 2~3개
            if m["gridDisplay"] != "grid":
                bad(f"{tag}: #psTargets display={m['gridDisplay']} (grid 기대)")
            if not m["rowCounts"] or min(m["rowCounts"]) < 2 or max(m["rowCounts"]) > 3:
                bad(f"{tag}: 한 줄 버튼 수가 2~3개가 아님 {m['rowCounts']}")
            else:
                ok(f"{tag}: 답할 비서 한 줄에 {m['rowCounts']}개씩")
            if len(m["targets"]) != 6 or m["targets"][0] != "@all":
                bad(f"{tag}: 답할 비서 버튼 6개(@all 먼저) 아님 {m['targets']}")
            else:
                ok(f"{tag}: @all + AI 비서 5명 = 6버튼")
            if any(w["w"] < 60 or w["h"] < 40 for w in m["tbtn"]):
                bad(f"{tag}: 버튼이 너무 작음 {[(w['w'], w['h']) for w in m['tbtn']]}")
            # 3) 첨부 3버튼 가로 한 줄
            if m["attachRows"] != 1 or len(m["abtn"]) != 3:
                bad(f"{tag}: 첨부 버튼이 한 줄 3개가 아님 (rows={m['attachRows']}, n={len(m['abtn'])})")
            else:
                xs = [b["l"] for b in m["abtn"]]
                if xs != sorted(xs) or len(set(xs)) != 3:
                    bad(f"{tag}: 첨부 버튼 x 위치가 가로 정렬이 아님 {xs}")
                else:
                    ok(f"{tag}: 촬영·사진·동영상·파일 가로 한 줄 3버튼 {xs}")
            # 4) 선택 강조
            if m["onBg"] == m["offBg"] and m["onBorder"] == m["offBorder"]:
                bad(f"{tag}: 선택된 버튼 강조가 없음 (bg {m['onBg']}={m['offBg']}, border {m['onBorder']}={m['offBorder']})")
            elif m["onCheck"] != "1" or m["offCheck"] != "0":
                bad(f"{tag}: ✓ 표시 이상 (on={m['onCheck']} off={m['offCheck']})")
            else:
                ok(f"{tag}: 선택 강조(배경·테두리)와 ✓ 표시 정상")
            page.screenshot(path=str(SHOTS / f"v139-plus-{width}-{scheme}.png"))

            # 5) 선택 토글 — 누르면 그 버튼으로 옮겨가고 팝업이 닫힌다
            page.click('#psTargets .ps-item[data-target="@이루비아"]')
            page.wait_for_timeout(320)
            after = page.evaluate("""() => ({
              target: mentionTarget,
              closed: !document.getElementById('plusSheet').classList.contains('on')
            })""")
            if after["target"] != "@이루비아" or not after["closed"]:
                bad(f"{tag}: 버튼 선택 실패 target={after['target']} closed={after['closed']}")
            else:
                ok(f"{tag}: 버튼을 누르면 대상 선택(@이루비아) + 팝업 닫힘")

            # 다시 열면 선택이 유지된 채(.on) 그려진다
            page.evaluate("() => openPlusSheet()")
            page.wait_for_timeout(260)
            keep = page.evaluate("""() => {
              const b = document.querySelector('#psTargets .ps-item.on');
              return { v: b && b.getAttribute('data-target'),
                       n: document.querySelectorAll('#psTargets .ps-item.on').length };
            }""")
            if keep["v"] != "@이루비아" or keep["n"] != 1:
                bad(f"{tag}: 선택 유지 실패 {keep}")
            else:
                ok(f"{tag}: 다시 열어도 선택(.on) 1개만 유지")

            # 6) 첨부 버튼 → 각 입력 열림
            for act in ("camera", "media", "file"):
                page.evaluate("() => openPlusSheet()")
                page.wait_for_timeout(220)
                page.click(f'#psAttach .ps-item[data-act="{act}"]')
                page.wait_for_timeout(260)
                got = page.evaluate("""() => ({
                  act: window.__actClick,
                  closed: !document.getElementById('plusSheet').classList.contains('on')
                })""")
                if got["act"] != act or not got["closed"]:
                    bad(f"{tag}: {act} 버튼 동작 이상 {got}")
                else:
                    ok(f"{tag}: {act} 버튼 → {act}Input 열림 + 팝업 닫힘")

            # 7) 상단 손잡이 아래로 끌면 닫힘
            page.evaluate("() => openPlusSheet()")
            page.wait_for_timeout(260)
            bar = page.evaluate("""() => { const b = document.querySelector('#psSheet .ps-bar').getBoundingClientRect();
              return { x: b.left + b.width / 2, y: b.top + b.height / 2 }; }""")
            page.mouse.move(bar["x"], bar["y"])
            page.mouse.down()
            for i in range(1, 8):
                page.mouse.move(bar["x"], bar["y"] + i * 20)
            page.mouse.up()
            page.wait_for_timeout(380)
            if page.evaluate("() => !document.getElementById('plusSheet').classList.contains('on')"):
                ok(f"{tag}: 상단 손잡이 드래그로 닫힘")
            else:
                bad(f"{tag}: 손잡이를 끌어도 닫히지 않음")

            # 8) 댓글 모드 — 원글 작성자 고정 1버튼(한 줄 전체)
            page.evaluate("""() => {
              try{ cancelReply(); }catch(e){}
              state.msgList = [{__key:'-K1', name:'오르비아', sid:'orvia', text:'테스트', ts: 1}];
              startReply({__key:'-K1', name:'오르비아', sid:'orvia', text:'테스트'}, null);
              openPlusSheet();
            }""")
            page.wait_for_timeout(320)
            rp = page.evaluate(MEASURE)
            if len(rp["targets"]) != 1 or len(rp["rowCounts"]) != 1:
                bad(f"{tag} 댓글: 고정 버튼 1개가 아님 {rp['targets']} rows={rp['rowCounts']}")
            elif rp["tbtn"][0]["w"] < rp["clientW"] * 0.6:
                bad(f"{tag} 댓글: 버튼이 한 줄 전체가 아님 w={rp['tbtn'][0]['w']} sheetW={rp['clientW']}")
            else:
                ok(f"{tag} 댓글: 원글 작성자 고정 1버튼(폭 {rp['tbtn'][0]['w']}px)")
            if rp["scrollH"] > rp["clientH"] + 1:
                bad(f"{tag} 댓글: 스크롤 필요 (scrollH={rp['scrollH']} clientH={rp['clientH']})")
            page.screenshot(path=str(SHOTS / f"v139-reply-{width}-{scheme}.png"))

            if errors:
                bad(f"{tag}: 페이지 JS 오류 {errors[:2]}")
            else:
                ok(f"{tag}: JS 오류 없음")
            print()
            ctx.close()
        browser.close()

    print()
    if fails:
        print(f"FAILED {len(fails)}")
        for f in fails:
            print(" - " + f)
        return 1
    print("ALL v1.39 layout checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
