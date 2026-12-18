#!/usr/bin/env python3
"""v1.46 점검 — [AI대화방] 완전 삭제 + 2공간(대회의실·작업실) 정리.

로컬 index.html 을 실제 Chromium 으로 열고(firebase·RTDB 스텁) 화면을 그려 잰다.
- 방 칩 2개(🏛️ 대회의실 · 🤖 작업실) · 지금 고른 방의 역할 한 줄(roomLegend)
- AI대화방 칩·역할 안내·입력창 안내·빈 방 안내가 화면 어디에도 없다
- goRoom('ai_talk') 은 대회의실로 떨어진다(없는 방) · ROOMS/AI_ONLY_ROOMS 에 ai_talk 없음
- 방 전환: 방마다 그 방의 글만 · 작업실에서는 작업장 탭 7종 유지(v1.44 회귀)
- 작업실에 쓴 글은 office/messages/ai_room 으로 저장(tab 유지), ai_talk 저장 0건
- ⚙️ 설정 → 📖 사용 설명서(2공간): 대장/비서는 2행, 참여인원은 대회의실 1행 · 흐름도에 AI대화방 없음
- 참여인원(비AI): 방 칩 비노출 · visibleRooms()는 hall 뿐 · ai_room 진입 거부
- 정적: 실행 코드에 'ai_talk' 문자열 0건(공지 이력 제외) · PO_VERSION 1.46 · sw.js v146
- 320·360·390px 라이트/다크 + PC(1280): 가로 넘침 없음 · JS/콘솔 오류 0

실행:  python3 tests/test_v146_layout.py
"""
import json
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "index.html").resolve()
SW = (ROOT / "sw.js").resolve()
SHOTS = ROOT.parent.parent / "work" / "shots"
SHOTS.mkdir(parents=True, exist_ok=True)

LIB = "/workspace/tmp/syslibs2/root/usr/lib/x86_64-linux-gnu:/workspace/tmp/syslibs/root/usr/lib/x86_64-linux-gnu"
EXE = "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome"

NOW = 1797557000000          # 2026-12-18 10:2x KST 부근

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
    ai_room: Object.values(a.db.office.messages.ai_room).map(function(m, i){ return Object.assign({__key:'-a' + (i+1)}, m); })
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
  out.roomsCfg = (typeof ROOMS !== 'undefined') ? ROOMS.map(r => r.id) : [];
  out.aiOnly = (typeof AI_ONLY_ROOMS !== 'undefined') ? Object.keys(AI_ONLY_ROOMS) : [];
  out.messagesKeys = (typeof state !== 'undefined') ? Object.keys(state.messages) : [];
  /* 채팅방 화면 어디에도 AI대화방 흔적이 없어야 한다(공지 영역 제외) */
  out.talkText = ['#roomPills', '#roomLegend', '#workTabs', '#chatBox'].map(sel => {
    const n = q(sel); return n ? (n.textContent || '') : '';
  }).join(' ') + ' ' + out.placeholder;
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


def static_checks(bad, ok):
    src = HTML.read_text(encoding="utf-8")
    start = src.index("var PO_NOTICES")
    end = src.index("\n];", start)
    code = src[:start] + src[end:]
    # 실행 코드(공지 이력 제외)에 'ai_talk' 문자열 리터럴이 없어야 한다
    hits = [i for i in ("'ai_talk'", '"ai_talk"') if i in code]
    if hits:
        bad("정적: 실행 코드에 ai_talk 문자열이 남아 있음 %s" % hits)
    else:
        ok("정적: 실행 코드에 'ai_talk' 문자열 0건 (공지 이력만 남음)")
    if "var PO_VERSION = '1.46'" not in src:
        bad("정적: PO_VERSION 이 1.46 이 아님")
    else:
        ok("정적: PO_VERSION = 1.46")
    sw = SW.read_text(encoding="utf-8")
    if "pickle-office-v146" not in sw:
        bad("정적: sw.js 캐시 이름이 pickle-office-v146 이 아님")
    else:
        ok("정적: sw.js 캐시 pickle-office-v146")
    if "AI_ONLY_ROOMS = {ai_room:1}" not in src:
        bad("정적: AI_ONLY_ROOMS 에 ai_room 만 남지 않음")
    else:
        ok("정적: AI_ONLY_ROOMS = {ai_room:1}")
    if "messages:{hall:[], ai_room:[]}" not in src:
        bad("정적: state.messages 기본값에 ai_talk 가 남아 있음")
    else:
        ok("정적: state.messages 기본값 hall·ai_room")


def main() -> int:
    env = dict(os.environ)
    env["LD_LIBRARY_PATH"] = LIB
    fails = []

    def bad(msg):
        fails.append(msg)
        print("FAIL " + msg)

    def ok(msg):
        print("PASS " + msg)

    static_checks(bad, ok)
    print()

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
            ctx.add_init_script("window.__DB = %s;" % json.dumps(DB))
            ctx.add_init_script(STUB)
            ctx.route(lambda url: ("gstatic" in url) or ("firebaseio" in url), lambda route: route.abort())
            page, errors, cons = new_page(ctx, {"owner": True, "ai": False})

            # ---------- 대회의실: 칩 2개 + 역할 한 줄 ----------
            m = page.evaluate(MEASURE)
            if not m["pillsOn"]:
                bad(f"{tag}: 방 칩이 보이지 않음")
            elif [x["id"] for x in m["pills"]] != ["hall", "ai_room"]:
                bad(f"{tag}: 방 칩 순서/ID 이상 {[x['id'] for x in m['pills']]}")
            elif not (m["pills"][0]["on"] and "대회의실" in m["pills"][0]["t"]):
                bad(f"{tag}: 대회의실 칩이 선택 상태가 아님 {m['pills']}")
            else:
                ok(f"{tag}: 방 칩 2개 — {' / '.join(x['t'] for x in m['pills'])}")
            if m["pillScroll"] and m["pillScroll"]["sw"] > m["pillScroll"]["cw"] + 1:
                bad(f"{tag}: 방 칩이 한 줄에 다 보이지 않음 {m['pillScroll']}")
            else:
                ok(f"{tag}: 방 칩 2개가 가로 잘림 없이 보임 {m['pillScroll']}")
            if m["pills"] and m["pills"][1]["t"] != "🤖 작업실":
                bad(f"{tag}: 둘째 칩 이름 '{m['pills'][1]['t']}' (🤖 작업실 기대)")
            else:
                ok(f"{tag}: 둘째 칩 이름 🤖 작업실")
            if "AI대화방" in m["talkText"] or "AI대화방" in m["legend"]:
                bad(f"{tag}: 채팅방 화면에 AI대화방 흔적 — '{m['talkText'][:200]}'")
            else:
                ok(f"{tag}: 채팅방 화면(칩·역할 안내·작업장 탭·말풍선·입력창)에 AI대화방 0건")
            if m["roomsCfg"] != ["hall", "ai_room"]:
                bad(f"{tag}: ROOMS 구성 {m['roomsCfg']} (hall·ai_room 기대)")
            if m["aiOnly"] != ["ai_room"]:
                bad(f"{tag}: AI_ONLY_ROOMS {m['aiOnly']} (ai_room 만 기대)")
            if sorted(m["messagesKeys"]) != ["ai_room", "hall"]:
                bad(f"{tag}: state.messages 키 {m['messagesKeys']}")
            else:
                ok(f"{tag}: ROOMS·AI_ONLY_ROOMS·state.messages 에 ai_talk 없음")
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
            if m["placeholder"] != "메시지를 입력하세요":
                bad(f"{tag}: 대회의실 입력창 안내 '{m['placeholder']}'")
            if m["doc"] > m["w"] + 1 or m["bad"]:
                bad(f"{tag}: 대회의실 가로 넘침 doc={m['doc']} w={m['w']} {m['bad'][:4]}")
            else:
                ok(f"{tag}: 대회의실 가로 넘침 없음")
            page.screenshot(path=str(SHOTS / f"v146-hall-{width}-{scheme}.png"), full_page=True)

            # ---------- 없는 방(ai_talk)으로 가도 대회의실에 머문다 ----------
            gone = page.evaluate("""() => {
              var before = state.room;
              try{ goRoom('ai_talk'); }catch(e){ return {err: String(e)}; }
              var after = state.room;
              goRoom('hall');
              return { before: before, after: after };
            }""")
            if gone.get("err") or gone["after"] != "hall":
                bad(f"{tag}: goRoom('ai_talk') 결과 {gone}")
            else:
                ok(f"{tag}: goRoom('ai_talk') → 대회의실로 떨어짐 · 오류 없음")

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
            if "AI대화방" in m["talkText"]:
                bad(f"{tag}: 작업실 화면에 AI대화방 흔적")
            if "작업장에" not in m["placeholder"]:
                bad(f"{tag}: 작업실 입력창 안내 '{m['placeholder']}'")
            else:
                ok(f"{tag}: 작업실 입력창 안내 '{m['placeholder']}'")
            if m["doc"] > m["w"] + 1 or m["bad"]:
                bad(f"{tag}: 작업실 가로 넘침 doc={m['doc']} w={m['w']} {m['bad'][:4]}")
            else:
                ok(f"{tag}: 작업실 가로 넘침 없음")
            page.screenshot(path=str(SHOTS / f"v146-airoom-{width}-{scheme}.png"), full_page=True)

            # ---------- 작업실 글쓰기 → office/messages/ai_room (tab 유지) ----------
            page.click("#workTabs .wtb[data-wt='shop']")
            page.wait_for_timeout(250)
            page.fill("#msgInput", "상세페이지 보완")
            page.click("#sendBtn")
            page.wait_for_timeout(500)
            w = page.evaluate("() => (window.__WRITES || []).filter(x => String(x.path).indexOf('office/') === 0)")
            paths = [x["path"] for x in w]
            if "office/messages/ai_room" not in paths:
                bad(f"{tag}: 작업실 글이 ai_room 으로 저장되지 않음 {paths[-4:]}")
            elif any("ai_talk" in str(x.get("path", "")) or "ai_talk" in json.dumps(x.get("val") or {}, ensure_ascii=False) for x in w):
                bad(f"{tag}: ai_talk 경로/값으로 쓰기가 발생 {paths[-4:]}")
            elif (w[-1]["val"] or {}).get("tab") != "shop":
                bad(f"{tag}: 작업실 글의 tab 기록 이상 {w[-1]['val']}")
            else:
                ok(f"{tag}: 작업실 글 → ai_room · tab='shop' 유지 · ai_talk 쓰기 0건")

            # ---------- 설정 → 📖 사용 설명서(2공간) ----------
            page.evaluate("() => { setView('settings'); }")
            page.wait_for_timeout(400)
            g = page.evaluate("""() => {
              const card = [].find.call(document.querySelectorAll('#settingsList .setcard'),
                c => ((c.querySelector('.setlb') || {}).textContent || '').indexOf('사용 설명서') === 0);
              if(!card) return null;
              return { label: (card.querySelector('.setlb') || {}).textContent || '',
                       rows: [].map.call(card.querySelectorAll('.sgrow .sgtx b'), b => b.textContent.trim()),
                       flow: (card.querySelector('.sgflow') || {}).textContent || '',
                       note: [].map.call(card.querySelectorAll('.setnote'), n => n.textContent).join(' '),
                       doc: document.documentElement.scrollWidth, w: window.innerWidth };
            }""")
            if not g:
                bad(f"{tag}: 설정에 「사용 설명서」 항목이 없음")
            elif "2공간" not in g["label"]:
                bad(f"{tag}: 사용 설명서 이름 '{g['label']}' (2공간 기대)")
            elif g["rows"] != ["대회의실", "작업실"]:
                bad(f"{tag}: 사용 설명서 행 {g['rows']}")
            elif "작업실" not in g["flow"] or "대회의실" not in g["flow"]:
                bad(f"{tag}: 사용 설명서 흐름 안내 이상 '{g['flow']}'")
            elif "AI대화방" in (g["flow"] + g["note"] + " ".join(g["rows"])):
                bad(f"{tag}: 사용 설명서에 AI대화방 흔적")
            else:
                ok(f"{tag}: 설정 → {g['label']} — 2공간 + 흐름 안내 · AI대화방 0건")
            if g and g["doc"] > g["w"] + 1:
                bad(f"{tag}: 설정 화면 가로 넘침 doc={g['doc']} w={g['w']}")
            if width == 390 and scheme == "light":
                page.screenshot(path=str(SHOTS / "v146-settings-guide-390-light.png"), full_page=True)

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
            ctx2.add_init_script("window.__DB = %s;" % json.dumps(DB))
            ctx2.add_init_script(STUB)
            ctx2.route(lambda url: ("gstatic" in url) or ("firebaseio" in url), lambda route: route.abort())
            page2, errors2, cons2 = new_page(ctx2, {"owner": False, "ai": False})
            gm = page2.evaluate("""() => {
              var before = state.room;
              goRoom('ai_talk');
              var afterTalk = state.room;
              goRoom('ai_room');
              var afterRoom = state.room;
              setView('settings');
              var card = [].find.call(document.querySelectorAll('#settingsList .setcard'),
                c => ((c.querySelector('.setlb') || {}).textContent || '').indexOf('사용 설명서') === 0);
              return {
                before: before, afterTalk: afterTalk, afterRoom: afterRoom,
                rooms: visibleRooms(), unread: unreadNew('ai_room'),
                pillsOn: document.querySelector('#roomPills').classList.contains('on'),
                guideLabel: card ? (card.querySelector('.setlb') || {}).textContent : null,
                guideRows: card ? [].map.call(card.querySelectorAll('.sgrow .sgtx b'), b => b.textContent.trim()) : null,
                doc: document.documentElement.scrollWidth, w: window.innerWidth
              };
            }""")
            if gm["afterTalk"] == "ai_talk" or gm["afterRoom"] == "ai_room":
                bad(f"{tag}: 참여인원이 AI 방으로 들어가짐 ({gm['afterTalk']}/{gm['afterRoom']})")
            elif gm["rooms"] != ["hall"]:
                bad(f"{tag}: 참여인원 visibleRooms {gm['rooms']}")
            elif gm["unread"]:
                bad(f"{tag}: 참여인원에게 작업실 새 글 배지가 잡힘")
            elif gm["pillsOn"]:
                bad(f"{tag}: 참여인원에게 방 칩이 보임")
            else:
                ok(f"{tag}: 참여인원 — AI 방 진입 거부 · 방 칩 비노출")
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
                page2.screenshot(path=str(SHOTS / "v146-guest-390-light.png"), full_page=True)
            ctx2.close()
            print()
        browser.close()

    print()
    if fails:
        print(f"FAILED {len(fails)}")
        for x in fails:
            print(" - " + x)
        return 1
    print("ALL v1.46 checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
