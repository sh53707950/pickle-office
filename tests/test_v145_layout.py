#!/usr/bin/env python3
"""v1.45 점검 — [AI대화방] 신설 + 3공간(대회의실·작업실·AI대화방) 역할 구분.

로컬 index.html 을 실제 Chromium 으로 열고(firebase·RTDB 스텁) 화면을 그려 잰다.
- 방 칩 3개(🏛️ 대회의실 · 🤖 작업실 · 💬 AI대화방) · 지금 고른 방의 역할 한 줄(roomLegend)
- 방 전환: 방마다 그 방의 글만 · AI대화방에서는 작업장 탭 7종이 숨고 입력창 안내가 바뀐다
- AI대화방에 쓴 글은 office/messages/ai_talk 로 저장(tab 필드 없음), 작업실 글은 tab 유지
- 참여인원(비AI): 방 칩이 보이지 않고, visibleRooms()는 hall 뿐, goRoom('ai_talk')은 거부
- ⚙️ 설정 → 📖 사용 설명서(3공간): 대장/비서는 3개, 참여인원은 대회의실 1개만
- v1.44 회귀: 작업실 작업장 탭 7종·탭 필터 그대로
- 320·360·390px 라이트/다크 + PC(1280): 가로 넘침 없음 · JS/콘솔 오류 0

실행:  python3 tests/test_v145_layout.py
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

NOW = 1797511200000          # 2026-12-17 21:40 KST 부근

ASSISTANTS = {
    "orvia": {"name": "오르비아", "kind": "ai", "role": "총괄 비서", "order": 1, "emoji": "🟣"},
    "iruvia": {"name": "이루비아", "kind": "ai", "role": "현장 비서", "order": 2, "emoji": "🔵"},
    "owner": {"name": "대장", "kind": "human", "role": "대장", "order": 5, "emoji": "👑"},
}

DB = {
    "office": {
        "messages": {
            "hall": {"-h1": {"sid": "orvia", "name": "오르비아", "emoji": "🟣", "ts": NOW - 9000, "text": "대회의실 종합 보고"}},
            "ai_room": {
                "-a1": {"sid": "me", "name": "대장", "emoji": "👑", "ts": NOW - 8000, "text": "일반 작업 글"},
                "-a2": {"sid": "iruvia", "name": "이루비아", "emoji": "🔵", "ts": NOW - 7000, "text": "스마트T 점검", "tab": "smartt"},
                "-a3": {"sid": "orvia", "name": "오르비아", "emoji": "🟣", "ts": NOW - 6000, "text": "상세페이지 초안", "tab": "shop"},
            },
            "ai_talk": {
                "-t1": {"sid": "orvia", "name": "오르비아", "emoji": "🟣", "ts": NOW - 5000, "text": "대회의실에 올릴지 의견 주세요"},
                "-t2": {"sid": "iruvia", "name": "이루비아", "emoji": "🔵", "ts": NOW - 4000, "text": "저는 총액 기준으로 정리하는 게 좋겠어요"},
            },
        }
    }
}

STUB = r"""
(function(){
  window.__WRITES = [];
  var DB = window.__DB || {};
  function get(path){
    var cur = DB, parts = String(path).split('/');
    for(var i = 0; i < parts.length; i++){
      if(cur == null) return null;
      cur = cur[parts[i]];
    }
    return cur === undefined ? null : cur;
  }
  function makeRef(path){
    var r = {
      path: path,
      on: function(ev, cb){ setTimeout(function(){ cb({ val: function(){ return get(path); }, exists: function(){ return get(path) !== null; } }); }, 0); return cb; },
      off: function(){},
      once: function(){ return Promise.resolve({ val: function(){ return get(path); }, exists: function(){ return get(path) !== null; } }); },
      push: function(v){ window.__WRITES.push({op:'push', path:path, val:v}); var p = Promise.resolve({ key: '-Knew' }); p.key = '-Knew'; return p; },
      set: function(v){ window.__WRITES.push({op:'set', path:path, val:v}); return Promise.resolve(); },
      update: function(v){ window.__WRITES.push({op:'update', path:path, val:v}); return Promise.resolve(); },
      remove: function(){ window.__WRITES.push({op:'remove', path:path}); return Promise.resolve(); },
      child: function(k){ return makeRef(path + '/' + k); },
      limitToLast: function(){ return r; },
      orderByKey: function(){ return r; },
      orderByChild: function(){ return r; },
      endAt: function(){ return r; },
      startAt: function(){ return r; }
    };
    return r;
  }
  window.firebase = {
    initializeApp: function(){},
    database: function(){ return { ref: makeRef }; },
    auth: function(){
      return {
        onAuthStateChanged: function(cb){ setTimeout(function(){ cb(null); }, 0); },
        onIdTokenChanged: function(cb){ setTimeout(function(){ cb(null); }, 0); },
        setPersistence: function(){ return Promise.resolve(); },
        signInWithPopup: function(){ return Promise.resolve(); },
        signOut: function(){ return Promise.resolve(); },
        signInAnonymously: function(){ return Promise.resolve({ user: null }); },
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
  try{ noUserBrowse = function(){ try{ hideBrowse(); }catch(e){} try{ poSplashDone(); }catch(e){} }; }catch(e){}
  document.body.classList.remove('po-boot');
  document.body.classList.remove('browse-mode');
  var st = document.createElement('style');
  st.textContent = '#browse,#poSplash,#entry{display:none!important}';
  document.head.appendChild(st);
}
"""

SET_MEMBER = """(a) => {
  state.isOwner = !!a.owner;
  state.isApproved = true;
  state.isAiMember = !!a.ai;
  state.assistants = a.assistants;
  state.selfProfile = a.owner ? { name: '대장' } : { id: 'uA1', name: '참여자', kind: 'human' };
  state.sender = a.owner ? 'me' : 'uA1';
  state.room = 'hall';
  poDeviceId = function(){ return 'uA1'; };
}
"""

OPEN_ROOM = """(a) => {
  state.messages = {
    hall: Object.values(a.db.office.messages.hall).map(function(m, i){ return Object.assign({__key:'-h' + (i+1)}, m); }),
    ai_room: Object.values(a.db.office.messages.ai_room).map(function(m, i){ return Object.assign({__key:'-a' + (i+1)}, m); }),
    ai_talk: Object.values(a.db.office.messages.ai_talk).map(function(m, i){ return Object.assign({__key:'-t' + (i+1)}, m); })
  };
  try{ localStorage.removeItem('po_wtSeen'); localStorage.removeItem('po_lastSeen'); }catch(e){}
  setView('chat');
  if(a.room) goRoom(a.room);
  renderChat();
}
"""

MEASURE = r"""() => {
  const q = s => document.querySelector(s);
  const wrap = q('#roomPills');
  const lg = q('#roomLegend');
  const wt = q('#workTabs');
  const out = { w: window.innerWidth, doc: document.documentElement.scrollWidth };
  out.pillsOn = !!wrap && wrap.classList.contains('on');
  out.pillScroll = wrap ? { sw: wrap.scrollWidth, cw: wrap.clientWidth } : null;
  out.pills = wrap ? [].map.call(wrap.querySelectorAll('.rpill'), b => ({
      id: b.getAttribute('data-room'), t: b.textContent.replace(/\s+/g, ' ').trim(),
      on: b.classList.contains('on'), title: b.title || '' })) : [];
  out.legendOn = !!lg && lg.classList.contains('on');
  out.legend = lg ? lg.textContent.replace(/\s+/g, ' ').trim() : '';
  out.legendLines = lg && lg.getBoundingClientRect().height ? Math.round(lg.getBoundingClientRect().height / 16) : 0;
  out.wtOn = !!wt && wt.classList.contains('on');
  out.wtCount = wt ? wt.querySelectorAll('.wtb').length : 0;
  out.room = (typeof state !== 'undefined') ? state.room : '';
  out.bubbles = [].map.call(document.querySelectorAll('#chatBox .msg .bubble'), b => b.textContent.trim());
  out.placeholder = (q('#msgInput') || {}).placeholder || '';
  out.bad = [];
  document.querySelectorAll('#view-chat *').forEach(el => {
    const r = el.getBoundingClientRect();
    if(!r.width && !r.height) return;
    if(el.closest('.wtabs') || el.closest('.chatbox') || el.closest('#chatSearch') || el.closest('.roompills')) return;
    if(r.right > window.innerWidth + 1 || r.left < -1) out.bad.push((el.className || el.tagName) + '@' + Math.round(r.right));
  });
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

    def new_page(ctx, who):
        page = ctx.new_page()
        errors, cons = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: cons.append(m.text) if m.type == "error" else None)
        page.goto(HTML.as_uri())
        page.wait_for_timeout(800)
        page.evaluate(HIDE)
        page.wait_for_timeout(300)
        page.evaluate(HIDE)
        page.evaluate(SET_MEMBER, {"assistants": ASSISTANTS, **who})
        page.evaluate(OPEN_ROOM, {"db": DB})
        page.wait_for_timeout(300)
        return page, errors, cons

    def real_console(cons):
        return [c for c in cons if not any(k in c for k in
                ("ERR_FAILED", "ERR_BLOCKED", "net::", "Failed to load resource", "firebase"))]

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=EXE, args=["--no-sandbox"], env=env)
        targets = [(320, "light", True), (320, "dark", True), (360, "light", True), (360, "dark", True),
                   (390, "light", True), (390, "dark", True), (1280, "light", False)]
        for width, scheme, mobile in targets:
            tag = f"{width}px·{scheme}"
            ctx = browser.new_context(viewport={"width": width, "height": 900}, color_scheme=scheme,
                                      has_touch=mobile, is_mobile=mobile,
                                      device_scale_factor=2 if mobile else 1,
                                      timezone_id="Asia/Seoul", locale="ko-KR")
            ctx.add_init_script("window.__DB = %s;" % __import__("json").dumps(DB))
            ctx.add_init_script(STUB)
            ctx.route(lambda url: ("gstatic" in url) or ("firebaseio" in url), lambda route: route.abort())
            page, errors, cons = new_page(ctx, {"owner": True, "ai": False})

            # ---------- 대회의실: 칩 3개 + 역할 한 줄 ----------
            m = page.evaluate(MEASURE)
            if not m["pillsOn"]:
                bad(f"{tag}: 방 칩이 보이지 않음")
            elif [x["id"] for x in m["pills"]] != ["hall", "ai_room", "ai_talk"]:
                bad(f"{tag}: 방 칩 순서/ID 이상 {[x['id'] for x in m['pills']]}")
            elif not (m["pills"][0]["on"] and "대회의실" in m["pills"][0]["t"]):
                bad(f"{tag}: 대회의실 칩이 선택 상태가 아님 {m['pills']}")
            else:
                ok(f"{tag}: 방 칩 3개 — {' / '.join(x['t'] for x in m['pills'])}")
            if m["pillScroll"] and m["pillScroll"]["sw"] > m["pillScroll"]["cw"] + 1:
                bad(f"{tag}: 방 칩이 한 줄에 다 보이지 않음 {m['pillScroll']}")
            else:
                ok(f"{tag}: 방 칩 3개가 가로 잘림 없이 보임 {m['pillScroll']}")
            # v1.45.1: 둘째 칩 이름은 「🤖 작업실」 — 옛 이름(전용방)이 화면 어디에도 남지 않는다
            if m["pills"][1]["t"] != "🤖 작업실":
                bad(f"{tag}: 둘째 칩 이름 '{m['pills'][1]['t']}' (🤖 작업실 기대)")
            elif page.evaluate("(o) => { const q = s => document.querySelector(s); const t = ((q('#roomPills')||{}).textContent||'') + ((q('#roomLegend')||{}).textContent||'') + ((q('#workTabs')||{}).textContent||'') + ((q('#msgInput')||{}).placeholder||''); return t.indexOf('전용방') !== -1; }"):
                bad(f"{tag}: 방 칩·역할 안내·입력창에 옛 이름(전용방)이 남아 있음")
            else:
                ok(f"{tag}: 칩 이름 🤖 작업실 · 방 칩·역할 안내·입력창에 옛 이름 0건")
            if not m["legendOn"] or "대회의실" not in m["legend"] or "결과만 공유" not in m["legend"]:
                bad(f"{tag}: 대회의실 역할 안내가 없음 '{m['legend']}'")
            else:
                ok(f"{tag}: 역할 안내 — {m['legend']}")
            if m["wtOn"]:
                bad(f"{tag}: 대회의실에서 작업장 탭이 보임")
            else:
                ok(f"{tag}: 대회의실 — 작업장 탭 숨김")
            if m["bubbles"] != ["대회의실 종합 보고"]:
                bad(f"{tag}: 대회의실 글 {m['bubbles']}")
            if m["doc"] > m["w"] + 1 or m["bad"]:
                bad(f"{tag}: 대회의실 가로 넘침 doc={m['doc']} w={m['w']} {m['bad'][:4]}")
            else:
                ok(f"{tag}: 대회의실 가로 넘침 없음")
            page.screenshot(path=str(SHOTS / f"v145-hall-{width}-{scheme}.png"), full_page=True)

            # ---------- 작업실: 작업장 탭 7종 유지 ----------
            page.click("#roomPills .rpill[data-room='ai_room']")
            page.wait_for_timeout(400)
            m = page.evaluate(MEASURE)
            if m["room"] != "ai_room":
                bad(f"{tag}: 작업실로 전환되지 않음 room={m['room']}")
            elif not m["wtOn"] or m["wtCount"] != 7:
                bad(f"{tag}: 작업실 작업장 탭 {m['wtCount']}개 (7개 기대)")
            elif "작업실" not in m["legend"] or "작업장 탭 7종" not in m["legend"]:
                bad(f"{tag}: 작업실 역할 안내 이상 '{m['legend']}'")
            elif len(m["bubbles"]) != 3:
                bad(f"{tag}: 작업실 글 {len(m['bubbles'])}건 (3건 기대) {m['bubbles']}")
            else:
                ok(f"{tag}: 작업실 — 작업장 탭 7종 · 글 3건 · 역할 안내")
            if m["doc"] > m["w"] + 1 or m["bad"]:
                bad(f"{tag}: 작업실 가로 넘침 doc={m['doc']} w={m['w']} {m['bad'][:4]}")
            else:
                ok(f"{tag}: 작업실 가로 넘침 없음")
            page.screenshot(path=str(SHOTS / f"v145-airoom-{width}-{scheme}.png"), full_page=True)

            # ---------- AI대화방 ----------
            page.click("#roomPills .rpill[data-room='ai_talk']")
            page.wait_for_timeout(400)
            m = page.evaluate(MEASURE)
            if m["room"] != "ai_talk":
                bad(f"{tag}: AI대화방으로 전환되지 않음 room={m['room']}")
            elif m["wtOn"]:
                bad(f"{tag}: AI대화방에서 작업장 탭이 보임")
            elif "AI대화방" not in m["legend"] or "의견" not in m["legend"] or "AI비서만" not in m["legend"]:
                bad(f"{tag}: AI대화방 역할 안내 이상 '{m['legend']}'")
            elif len(m["bubbles"]) != 2 or "의견 주세요" not in " ".join(m["bubbles"]):
                bad(f"{tag}: AI대화방 글 {m['bubbles']}")
            elif "AI대화방" not in m["placeholder"]:
                bad(f"{tag}: AI대화방 입력창 안내 '{m['placeholder']}'")
            else:
                ok(f"{tag}: AI대화방 — 글 2건 · 작업장 탭 숨김 · 입력창 '{m['placeholder']}'")
            if m["legendLines"] > 3:
                bad(f"{tag}: 역할 안내가 {m['legendLines']}줄로 길어짐")
            else:
                ok(f"{tag}: 역할 안내 {m['legendLines']}줄 이내")
            if m["doc"] > m["w"] + 1 or m["bad"]:
                bad(f"{tag}: AI대화방 가로 넘침 doc={m['doc']} w={m['w']} {m['bad'][:4]}")
            else:
                ok(f"{tag}: AI대화방 가로 넘침 없음")
            page.screenshot(path=str(SHOTS / f"v145-aitalk-{width}-{scheme}.png"), full_page=True)

            # ---------- AI대화방 글쓰기 → office/messages/ai_talk ----------
            page.fill("#msgInput", "AI대화방에서 의견 정리합니다")
            page.click("#sendBtn")
            page.wait_for_timeout(500)
            w = page.evaluate("() => (window.__WRITES || []).filter(x => x.op === 'push' && String(x.path).indexOf('office/messages/') === 0)")
            if not w or w[-1]["path"] != "office/messages/ai_talk":
                bad(f"{tag}: AI대화방 글이 잘못된 경로로 저장됨 {w[-1] if w else None}")
            elif (w[-1]["val"] or {}).get("tab"):
                bad(f"{tag}: AI대화방 글에 작업장 tab 이 붙음 {w[-1]['val'].get('tab')}")
            else:
                ok(f"{tag}: AI대화방 글 → {w[-1]['path']} (tab 없음)")

            # 작업실 글은 tab 유지(v1.44 회귀)
            page.click("#roomPills .rpill[data-room='ai_room']")
            page.wait_for_timeout(300)
            page.click("#workTabs .wtb[data-wt='shop']")
            page.wait_for_timeout(250)
            page.fill("#msgInput", "상세페이지 보완")
            page.click("#sendBtn")
            page.wait_for_timeout(500)
            w2 = page.evaluate("() => (window.__WRITES || []).filter(x => x.op === 'push' && String(x.path).indexOf('office/messages/') === 0)")
            if not w2 or w2[-1]["path"] != "office/messages/ai_room" or (w2[-1]["val"] or {}).get("tab") != "shop":
                bad(f"{tag}: 작업실 글의 tab 기록 이상 {w2[-1] if w2 else None}")
            else:
                ok(f"{tag}: 작업실 글 → ai_room · tab='shop' 유지")

            # ---------- 설정 → 📖 사용 설명서(3공간) ----------
            page.evaluate("() => { setView('settings'); }")
            page.wait_for_timeout(400)
            g = page.evaluate("""() => {
              const card = [].find.call(document.querySelectorAll('#settingsList .setcard'),
                c => (c.querySelector('.setlb') || {}).textContent === '사용 설명서 (3공간)');
              if(!card) return null;
              return { rows: [].map.call(card.querySelectorAll('.sgrow .sgtx b'), b => b.textContent.trim()),
                       flow: (card.querySelector('.sgflow') || {}).textContent || '',
                       note: (card.querySelector('.setnote') || {}).textContent || '',
                       doc: document.documentElement.scrollWidth, w: window.innerWidth };
            }""")
            if not g:
                bad(f"{tag}: 설정에 「사용 설명서 (3공간)」 항목이 없음")
            elif g["rows"] != ["대회의실", "작업실", "AI대화방"]:
                bad(f"{tag}: 사용 설명서 3공간 행 {g['rows']}")
            elif "AI대화방" not in g["flow"] or "대회의실" not in g["flow"]:
                bad(f"{tag}: 사용 설명서 흐름 안내 이상 '{g['flow']}'")
            else:
                ok(f"{tag}: 설정 → 사용 설명서 — 3공간 + 흐름 안내")
            if g and g["doc"] > g["w"] + 1:
                bad(f"{tag}: 설정 화면 가로 넘침 doc={g['doc']} w={g['w']}")
            if width == 390 and scheme == "light":
                page.screenshot(path=str(SHOTS / "v145-settings-guide-390-light.png"), full_page=True)

            if errors:
                bad(f"{tag}: 페이지 JS 오류 {errors[:2]}")
            else:
                ok(f"{tag}: JS 오류 없음")
            real = real_console(cons)
            if real:
                bad(f"{tag}: 콘솔 오류 {real[:2]}")
            else:
                ok(f"{tag}: 콘솔 오류 없음")
            ctx.close()

            # ---------- 참여인원(비AI): AI 방이 보이지 않고 열리지도 않는다 ----------
            ctx2 = browser.new_context(viewport={"width": width, "height": 900}, color_scheme=scheme,
                                       has_touch=mobile, is_mobile=mobile,
                                       device_scale_factor=2 if mobile else 1,
                                       timezone_id="Asia/Seoul", locale="ko-KR")
            ctx2.add_init_script("window.__DB = %s;" % __import__("json").dumps(DB))
            ctx2.add_init_script(STUB)
            ctx2.route(lambda url: ("gstatic" in url) or ("firebaseio" in url), lambda route: route.abort())
            page2, errors2, cons2 = new_page(ctx2, {"owner": False, "ai": False})
            gm = page2.evaluate("""() => {
              var before = state.room;
              goRoom('ai_talk');
              var afterTalk = state.room;
              goRoom('ai_room');
              var afterRoom = state.room;
              var card = [].find.call(document.querySelectorAll('#settingsList .setcard') || [],
                c => (c.querySelector('.setlb') || {}).textContent === '사용 설명서 (3공간)');
              setView('settings');
              card = [].find.call(document.querySelectorAll('#settingsList .setcard'),
                c => (c.querySelector('.setlb') || {}).textContent === '사용 설명서 (3공간)');
              return {
                before: before, afterTalk: afterTalk, afterRoom: afterRoom,
                rooms: visibleRooms(), unread: unreadNew('ai_talk'),
                pillsOn: document.querySelector('#roomPills').classList.contains('on'),
                guideRows: card ? [].map.call(card.querySelectorAll('.sgrow .sgtx b'), b => b.textContent.trim()) : null,
                doc: document.documentElement.scrollWidth, w: window.innerWidth
              };
            }""")
            if gm["afterTalk"] == "ai_talk" or gm["afterRoom"] == "ai_room":
                bad(f"{tag}: 참여인원이 AI 방으로 들어가짐 ({gm['afterTalk']}/{gm['afterRoom']})")
            elif gm["rooms"] != ["hall"]:
                bad(f"{tag}: 참여인원 visibleRooms {gm['rooms']}")
            elif gm["unread"]:
                bad(f"{tag}: 참여인원에게 AI대화방 새 글 배지가 잡힘")
            elif gm["pillsOn"]:
                bad(f"{tag}: 참여인원에게 방 칩이 보임")
            else:
                ok(f"{tag}: 참여인원 — AI대화방·작업실 진입 거부 · 방 칩 비노출")
            if gm["guideRows"] != ["대회의실"]:
                bad(f"{tag}: 참여인원 사용 설명서 행 {gm['guideRows']} (대회의실 1개 기대)")
            else:
                ok(f"{tag}: 참여인원 사용 설명서 — 대회의실만 안내")
            if gm["doc"] > gm["w"] + 1:
                bad(f"{tag}: 참여인원 설정 화면 가로 넘침")
            if errors2:
                bad(f"{tag}: 참여인원 화면 JS 오류 {errors2[:2]}")
            if real_console(cons2):
                bad(f"{tag}: 참여인원 화면 콘솔 오류 {real_console(cons2)[:2]}")
            if width == 390 and scheme == "light":
                page2.screenshot(path=str(SHOTS / "v145-guest-390-light.png"), full_page=True)
            ctx2.close()
            print()
        browser.close()

    print()
    if fails:
        print(f"FAILED {len(fails)}")
        for x in fails:
            print(" - " + x)
        return 1
    print("ALL v1.45 checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
