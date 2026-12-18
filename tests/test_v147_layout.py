#!/usr/bin/env python3
"""v1.47 점검 — 채팅방 스크롤 위치 고정 (🏛️ 대회의실 · 🤖 작업실).

로컬 index.html 을 실제 Chromium 으로 열고(firebase·RTDB 스텁) 화면을 그려 잰다.

- 첫 입장·방 전환·작업장 탭 전환·본인 전송 직후에는 맨 아래(gap ≤ 2px)
- 맨 아래에서 새 글 → 따라 내려간다(맨 아래 유지)
- 위로 스크롤해 읽는 중 새 글·댓글·위쪽 글의 댓글 펼침·늦은 이미지·참여인원 갱신(renderChat 직접)
  → 기준 말풍선의 화면상 위치가 1px 이내로 고정
- 위를 보는 중 새 글이 오면 입력창 위 「↓ 새 메시지 N건」 버튼이 보이고, 누르면 맨 아래 + 버튼 숨김
- 320·360·390px 라이트/다크 + PC(1280): 가로 넘침 없음 · JS/콘솔 오류 0
- v1.46 회귀: 방 칩 2개(대회의실·작업실) · 작업실 작업장 탭 7종 · 사용 설명서 2공간

실행:  python3 tests/test_v147_layout.py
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

# 스크롤을 재려면 글이 충분히 많고 길어야 한다 — 모바일 화면 기준 3~5화면 분량
def build_hall(n=26):
    out = {}
    for i in range(n):
        sid = "orvia" if i % 3 else "me"
        out["-h%03d" % i] = {
            "sid": sid, "name": "오르비아" if i % 3 else "대장",
            "emoji": "🟣" if i % 3 else "👑",
            "ts": NOW - (n - i) * 60000,
            "text": "%d번째 글 — 스크롤 위치 고정 시험용 본문입니다. 한 화면을 넘기도록 두세 줄 길이로 적습니다. "
                    "위쪽 글을 읽는 동안 새 글이 와도 보던 자리가 그대로여야 합니다." % i,
        }
    return out


HALL = build_hall()


def build_ai_room():
    out = {}
    for i in range(24):
        tab = ["general", "office", "smartt", "shop"][i % 4]
        m = {
            "sid": "iruvia" if i % 2 else "me", "name": "이루비아" if i % 2 else "대장",
            "emoji": "🔵" if i % 2 else "👑", "tab": tab,
            "ts": NOW - (24 - i) * 60000,
            "text": "%d번째 작업실 글 — 작업장 탭 %s. 스크롤 고정 시험용 본문입니다. 위쪽 글을 읽는 중 새 글이 와도 자리가 유지되어야 합니다." % (i, tab),
        }
        out["-a%03d" % i] = m
    return out


AIROOM = build_ai_room()
DB = {"office": {"messages": {"hall": HALL, "ai_room": AIROOM}}}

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
    hall: Object.values(a.db.office.messages.hall).map(function(m, i){ return Object.assign({__key:'-h' + String(i).padStart(3,'0')}, m); }),
    ai_room: Object.values(a.db.office.messages.ai_room).map(function(m, i){ return Object.assign({__key:'-a' + String(i).padStart(3,'0')}, m); })
  };
  try{ localStorage.removeItem('po_lastSeen'); }catch(e){}
  workTab = 'general';
  state.room = 'hall';
  /* 실제 앱과 같게 스크롤 관련 리스너를 붙인다(mountApp 과 동일) */
  bindUnreadScroll(); bindScrollBottom(); bindChatResize();
  setView('chat');
  renderChat();
  scrollChat();
}
"""

MEASURE = r"""() => {
  const box = document.querySelector('#chatBox');
  const br = box.getBoundingClientRect();
  const a = chatAnchorOf(box);
  let at = null;
  if(a){ const n = document.getElementById(a.id); if(n) at = { id: a.id, top: Math.round(n.getBoundingClientRect().top - br.top) }; }
  const btn = document.querySelector('#scrollBottomBtn');
  const shown = btn ? getComputedStyle(btn).display !== 'none' : false;
  const out = {
    w: window.innerWidth, doc: document.documentElement.scrollWidth,
    gap: Math.round(chatGapOf(box)), top: Math.round(box.scrollTop),
    stickHold: Date.now() < _chatStickHold, anchor: at,
    btn: { shown: shown, txt: btn ? String(btn.textContent || '').replace(/\s+/g, ' ').trim() : '',
           cls: btn ? String(btn.className) : '' },
    msgs: document.querySelectorAll('#chatBox .msg').length,
    room: state.room, workTab: (typeof workTab !== 'undefined') ? workTab : '',
    wtCount: document.querySelectorAll('#workTabs .wtb').length,
    wtOn: document.querySelector('#workTabs').classList.contains('on'),
    pills: [].map.call(document.querySelectorAll('#roomPills .rpill'), b => b.getAttribute('data-room'))
  };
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

SCROLL_UP = """(by) => {
  const b = document.querySelector('#chatBox');
  const prev = b.style.scrollBehavior;
  b.style.scrollBehavior = 'auto';
  b.scrollTop = Math.max(0, b.scrollTop - by);
  b.style.scrollBehavior = prev || '';
  return Math.round(chatGapOf(b));
}"""

ARRIVE = """(a) => {
  const cur = Object.assign({}, (window.__DB.office.messages[a.room] || {}));
  cur[a.key] = { sid: 'orvia', name: '오르비아', emoji: '🟣', ts: Date.now() + (a.delta || 1000),
                  tab: a.tab || undefined, text: a.text };
  window.__DB.office.messages[a.room] = cur;
  onRoomMessages(a.room, { val: function(){ return cur; } });
  return Object.keys(cur).length;
}"""

REPLY_ABOVE = """(a) => {
  const cur = window.__DB.office.messages[a.room];
  const keys = Object.keys(cur).sort();
  const target = keys[Math.max(0, keys.length - 9)];   /* 화면 위쪽 글 */
  cur[target].replies = Object.assign({}, cur[target].replies || {}, {
    '-rbig': { sid: 'orvia', name: '오르비아', ts: Date.now() + 500,
               text: ('위쪽 원글에 달린 긴 댓글입니다. 댓글 영역이 펼쳐지면 위쪽 높이가 크게 늘어납니다. ' + '\\n').repeat(12) }
  });
  openReplies[target] = true;
  onRoomMessages(a.room, { val: function(){ return cur; } });
  return target;
}"""

INSERT_IMG = """() => {
  const box = document.querySelector('#chatBox');
  const row = box.querySelector('.msg');
  if(!row) return false;
  const im = document.createElement('img');
  im.style.cssText = 'display:block;width:180px;height:360px';
  row.parentNode.insertBefore(im, row.nextSibling);
  return true;
}"""


def static_checks(bad, ok):
    src = HTML.read_text(encoding="utf-8")
    if "var PO_VERSION = '1.47'" not in src:
        bad("정적: PO_VERSION 이 1.47 이 아님")
    else:
        ok("정적: PO_VERSION = 1.47")
    sw = SW.read_text(encoding="utf-8")
    if "pickle-office-v147" not in sw:
        bad("정적: sw.js 캐시 이름이 pickle-office-v147 이 아님")
    else:
        ok("정적: sw.js 캐시 pickle-office-v147")
    # 공지 최상단 v1.47
    start = src.index("var PO_NOTICES = [")
    head = src[start:start + 400]
    if "id: 'v147'" not in head:
        bad("정적: PO_NOTICES 최상단이 v1.47 이 아님")
    else:
        ok("정적: PO_NOTICES 최상단 v1.47")
    for needle, label in (
        ("var CHAT_STICK_PX = 80", "맨 아래 판정 임계값(80px)"),
        ("var CHAT_PIN_MS = 450", "따라 내려간 뒤 450ms 잠금"),
        ("function chatLockRecheck", "높이 변화 2차 보정"),
        ("function chatBottomWatch", "늦은 이미지·리사이즈 재보정"),
        ("function chatScrollSnap", "재렌더 전 위치 스냅숏"),
        ("function poChatCommit", "조각(fragment) 일괄 교체"),
    ):
        if needle not in src:
            bad("정적: %s 코드가 없음 (%s)" % (label, needle))
        else:
            ok("정적: %s — %s" % (label, needle))
    # v1.46 회귀(정적)
    if "AI_ONLY_ROOMS = {ai_room:1}" not in src:
        bad("정적: AI_ONLY_ROOMS 가 ai_room 만 남지 않음")
    elif "messages:{hall:[], ai_room:[]}" not in src:
        bad("정적: state.messages 기본값 이상")
    else:
        ok("정적: 2공간(대회의실·작업실) 구조 유지")


def main() -> int:
    env = dict(os.environ)
    env["LD_LIBRARY_PATH"] = LIB
    fails = []
    passes = [0]

    def bad(msg):
        fails.append(msg)
        print("FAIL " + msg)

    def ok(msg):
        passes[0] += 1
        print("PASS " + msg)

    static_checks(bad, ok)
    print()

    def new_page(ctx, who):
        page = ctx.new_page()
        errors, cons = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: cons.append(m.text) if m.type == "error" else None)
        page.goto(HTML.as_uri())
        page.wait_for_timeout(700)
        page.evaluate(HIDE)
        page.wait_for_timeout(200)
        page.evaluate(SET_MEMBER, {"assistants": ASSISTANTS, **who})
        page.evaluate(OPEN_ROOM, {"db": DB})
        page.wait_for_timeout(900)          # 첫 렌더 + 이미지·카드 안정화
        return page, errors, cons

    def real_console(cons):
        return [c for c in cons if not any(k in c for k in
                ("ERR_FAILED", "ERR_BLOCKED", "net::", "Failed to load resource", "firebase"))]

    def near(a, b):
        return abs(a - b) <= 1

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=EXE, args=["--no-sandbox"], env=env)
        targets = [(320, "light", True), (320, "dark", True), (360, "light", True), (360, "dark", True),
                   (390, "light", True), (390, "dark", True), (1280, "light", False)]
        for width, scheme, mobile in targets:
            tag = f"{width}px·{scheme}"
            ctx = browser.new_context(viewport={"width": width, "height": 780}, color_scheme=scheme,
                                      has_touch=mobile, is_mobile=mobile,
                                      device_scale_factor=2 if mobile else 1,
                                      timezone_id="Asia/Seoul", locale="ko-KR")
            ctx.add_init_script("window.__DB = %s;" % json.dumps(DB))
            ctx.add_init_script(STUB)
            ctx.route(lambda url: ("gstatic" in url) or ("firebaseio" in url), lambda route: route.abort())
            page, errors, cons = new_page(ctx, {"owner": True, "ai": False})

            # ---------- 1. 첫 입장 → 맨 아래 ----------
            m = page.evaluate(MEASURE)
            if m["gap"] > 2:
                bad(f"{tag}: 첫 입장이 맨 아래가 아님 gap={m['gap']}")
            else:
                ok(f"{tag}: 첫 입장 — 맨 아래(gap {m['gap']}px)")
            if m["pills"] != ["hall", "ai_room"]:
                bad(f"{tag}: 방 칩 {m['pills']}")
            if m["wtOn"]:
                bad(f"{tag}: 대회의실에서 작업장 탭이 보임")
            elif m["msgs"] < 20:
                bad(f"{tag}: 대회의실 글 {m['msgs']}건 (20건 이상 기대)")
            else:
                ok(f"{tag}: 대회의실 — 글 {m['msgs']}건 · 방 칩 2개 · 작업장 탭 숨김")
            if m["btn"]["shown"]:
                bad(f"{tag}: 맨 아래인데 ↓ 버튼이 보임 ({m['btn']})")
            if m["doc"] > m["w"] + 1 or m["bad"]:
                bad(f"{tag}: 가로 넘침 doc={m['doc']} w={m['w']} {m['bad'][:3]}")
            else:
                ok(f"{tag}: 가로 넘침 없음")

            # ---------- 2. 맨 아래에서 새 글 → 따라 내려간다 ----------
            page.evaluate(ARRIVE, {"room": "hall", "key": "-hNEW1", "text": "맨 아래에서 받은 새 글", "delta": 5000})
            page.wait_for_timeout(700)
            m = page.evaluate(MEASURE)
            if m["gap"] > 2:
                bad(f"{tag}: 맨 아래에서 새 글을 받았는데 따라 내려가지 않음 gap={m['gap']}")
            else:
                ok(f"{tag}: 맨 아래에서 새 글 → 자동으로 맨 아래 유지")
            if "새 메시지" in m["btn"]["txt"]:
                bad(f"{tag}: 맨 아래인데 「새 메시지」 표시가 남음 '{m['btn']['txt']}'")

            # ---------- 2b. 따라 내려간 직후(잠금 450ms) 사용자가 위로 올리면 끌어내리지 않는다 ----------
            page.evaluate(ARRIVE, {"room": "hall", "key": "-hNEW1b", "text": "잠금 중에 도착한 새 글", "delta": 7000})
            page.wait_for_timeout(110)
            page.evaluate(SCROLL_UP, 600)
            page.wait_for_timeout(1100)
            m = page.evaluate(MEASURE)
            if m["gap"] < 400:
                bad(f"{tag}: 따라 내려간 직후 위로 올렸는데 다시 끌어내렸음 gap={m['gap']}")
            else:
                ok(f"{tag}: 잠금(450ms) 중 사용자 스크롤 → 끌어내리지 않음(gap {m['gap']}px)")
            # 다시 맨 아래로 돌려놓는다
            page.evaluate("""() => { const b = document.querySelector('#chatBox');
              const prev = b.style.scrollBehavior; b.style.scrollBehavior = 'auto';
              b.scrollTop = b.scrollHeight; b.style.scrollBehavior = prev || ''; }""")
            page.wait_for_timeout(300)
            # ---------- 3. 위로 올려 읽기 → 새 글에도 자리 고정 ----------
            gap_before = page.evaluate(SCROLL_UP, 700)
            page.wait_for_timeout(400)
            before = page.evaluate(MEASURE)
            if before["anchor"] is None or before["gap"] < 300:
                bad(f"{tag}: 위로 스크롤이 되지 않음 gap={before['gap']} anchor={before['anchor']} (스크롤 전 {gap_before})")
            else:
                ok(f"{tag}: 위로 스크롤 — gap {before['gap']}px · 기준 {before['anchor']['id']}@{before['anchor']['top']}px")
            page.evaluate(ARRIVE, {"room": "hall", "key": "-hNEW2", "text": "위쪽을 읽는 중 도착한 새 글", "delta": 9000})
            page.wait_for_timeout(900)
            after = page.evaluate(MEASURE)
            if before["anchor"] and after["anchor"]:
                moved = after["anchor"]["top"] - before["anchor"]["top"]
                same = (after["anchor"]["id"] == before["anchor"]["id"]) and near(after["anchor"]["top"], before["anchor"]["top"])
            else:
                moved, same = 9999, False
            if not same:
                bad(f"{tag}: 새 글 수신 뒤 보던 자리가 밀림 (기준 {before['anchor']} → {after['anchor']}, 이동 {moved}px)")
            else:
                ok(f"{tag}: 새 글 수신 → 기준 말풍선 화면 위치 고정 (±0px) · gap {before['gap']}→{after['gap']}px")
            if after["gap"] <= before["gap"] + 5:
                bad(f"{tag}: 새 글이 아래에 덧붙지 않음 gap {before['gap']}→{after['gap']}")
            if "새 메시지 1건" not in after["btn"]["txt"] or not after["btn"]["shown"]:
                bad(f"{tag}: 위를 보는 중인데 「새 메시지 1건」 버튼이 없음 {after['btn']}")
            else:
                ok(f"{tag}: 하단 버튼 표시 — '{after['btn']['txt']}'")

            # ---------- 4. 위쪽 글에 긴 댓글이 달려도(위 높이 증가) 고정 ----------
            page.evaluate(REPLY_ABOVE, {"room": "hall"})
            page.wait_for_timeout(1100)
            after2 = page.evaluate(MEASURE)
            if not (before["anchor"] and after2["anchor"] and after2["anchor"]["id"] == before["anchor"]["id"]
                    and near(after2["anchor"]["top"], before["anchor"]["top"])):
                bad(f"{tag}: 위쪽 댓글 펼침으로 자리가 밀림 ({before['anchor']} → {after2['anchor']})")
            else:
                ok(f"{tag}: 위쪽 댓글 펼침(높이 +)에도 자리 고정")

            # ---------- 5. 늦게 붙는 큰 이미지에도 고정 ----------
            inserted = page.evaluate(INSERT_IMG)
            page.wait_for_timeout(800)
            after3 = page.evaluate(MEASURE)
            if inserted and not (after3["anchor"] and near(after3["anchor"]["top"], before["anchor"]["top"])):
                bad(f"{tag}: 늦은 이미지 삽입으로 자리가 밀림 ({before['anchor']} → {after3['anchor']})")
            elif inserted:
                ok(f"{tag}: 늦은 이미지(높이 +360)에도 자리 고정")
            elif not inserted:
                bad(f"{tag}: 이미지 삽입 시험을 못 함(말풍선 없음)")

            # ---------- 6. 참여인원 갱신(renderChat 직접 경로)에도 고정 ----------
            page.evaluate("""() => {
              state.assistants = Object.assign({}, state.assistants, { orvia: { name: '오르비아', status: '작업중' } });
              chatRenderKeepPos();
            }""")
            page.wait_for_timeout(500)
            after4 = page.evaluate(MEASURE)
            if not (after4["anchor"] and near(after4["anchor"]["top"], before["anchor"]["top"])):
                bad(f"{tag}: renderChat 직접 경로에서 자리가 밀림 ({before['anchor']} → {after4['anchor']})")
            else:
                ok(f"{tag}: 참여인원 갱신(chatRenderKeepPos)에도 자리 고정")

            # ---------- 7. 버튼 클릭 → 맨 아래 + 버튼 숨김 ----------
            if after4["btn"]["shown"]:
                page.click("#scrollBottomBtn")
                page.wait_for_timeout(900)
                after5 = page.evaluate(MEASURE)
                if after5["gap"] > 2:
                    bad(f"{tag}: 「새 메시지」 버튼을 눌러도 맨 아래가 아님 gap={after5['gap']}")
                elif after5["btn"]["shown"]:
                    bad(f"{tag}: 버튼을 눌렀는데 ↓ 버튼이 남음 {after5['btn']}")
                else:
                    ok(f"{tag}: 버튼 클릭 → 맨 아래(gap {after5['gap']}px) · 버튼 숨김")
            else:
                bad(f"{tag}: 버튼 클릭 시험 불가 — 버튼이 보이지 않음")

            # ---------- 8. 본인 전송 직후 → 맨 아래 ----------
            page.evaluate(SCROLL_UP, 500)
            page.wait_for_timeout(300)
            page.fill("#msgInput", "스크롤 고정 시험 — 직접 보낸 글")
            page.click("#sendBtn")
            page.wait_for_timeout(900)
            m = page.evaluate(MEASURE)
            if m["gap"] > 2:
                bad(f"{tag}: 내가 보낸 직후 맨 아래가 아님 gap={m['gap']}")
            else:
                ok(f"{tag}: 본인 전송 직후 → 맨 아래")
            page.screenshot(path=str(SHOTS / f"v147-hall-{width}-{scheme}.png"), full_page=False)

            # ---------- 9. 🤖 작업실 — 탭 7종 · 탭 전환 맨 아래 · 새 글 고정 ----------
            page.click("#roomPills .rpill[data-room='ai_room']")
            page.wait_for_timeout(700)
            m = page.evaluate(MEASURE)
            if m["room"] != "ai_room" or not m["wtOn"] or m["wtCount"] != 7:
                bad(f"{tag}: 작업실 진입/작업장 탭 이상 room={m['room']} wt={m['wtCount']} on={m['wtOn']}")
            elif m["gap"] > 2:
                bad(f"{tag}: 방 전환 뒤 맨 아래가 아님 gap={m['gap']}")
            else:
                ok(f"{tag}: 작업실 — 작업장 탭 7종 · 방 전환 뒤 맨 아래(gap {m['gap']}px)")

            page.click("#workTabs .wtb[data-wt='shop']")
            page.wait_for_timeout(700)
            m = page.evaluate(MEASURE)
            if m["workTab"] != "shop" or m["gap"] > 2:
                bad(f"{tag}: 작업장 탭 전환 뒤 맨 아래가 아님 tab={m['workTab']} gap={m['gap']}")
            else:
                ok(f"{tag}: 작업장 탭(shop) 전환 → 그 탭 글 {m['msgs']}건 · 맨 아래")

            page.evaluate(SCROLL_UP, 500)
            page.wait_for_timeout(400)
            b2 = page.evaluate(MEASURE)
            page.evaluate(ARRIVE, {"room": "ai_room", "key": "-aNEW1", "tab": "shop",
                                   "text": "작업실 shop 탭에 도착한 새 글", "delta": 12000})
            page.wait_for_timeout(900)
            a2 = page.evaluate(MEASURE)
            if not (b2["anchor"] and a2["anchor"] and a2["anchor"]["id"] == b2["anchor"]["id"]
                    and near(a2["anchor"]["top"], b2["anchor"]["top"])):
                bad(f"{tag}: 작업실 새 글에서 자리가 밀림 ({b2['anchor']} → {a2['anchor']})")
            elif "새 메시지 1건" not in a2["btn"]["txt"]:
                bad(f"{tag}: 작업실 「새 메시지 1건」 버튼 없음 {a2['btn']}")
            else:
                ok(f"{tag}: 작업실(shop 탭) — 읽던 자리 고정 + '{a2['btn']['txt']}'")
            page.screenshot(path=str(SHOTS / f"v147-airoom-{width}-{scheme}.png"), full_page=False)

            # ---------- 10. 설정 → 사용 설명서(2공간) 회귀 ----------
            page.evaluate("() => { setView('settings'); }")
            page.wait_for_timeout(400)
            g = page.evaluate("""() => {
              const card = [].find.call(document.querySelectorAll('#settingsList .setcard'),
                c => ((c.querySelector('.setlb') || {}).textContent || '').indexOf('사용 설명서') === 0);
              if(!card) return null;
              return { label: (card.querySelector('.setlb') || {}).textContent || '',
                       rows: [].map.call(card.querySelectorAll('.sgrow .sgtx b'), b => b.textContent.trim()),
                       note: [].map.call(card.querySelectorAll('.setnote'), n => n.textContent).join(' '),
                       doc: document.documentElement.scrollWidth, w: window.innerWidth };
            }""")
            if not g:
                bad(f"{tag}: 설정 → 사용 설명서 없음")
            elif g["rows"] != ["대회의실", "작업실"]:
                bad(f"{tag}: 사용 설명서 행 {g['rows']}")
            elif "새 메시지" not in g["note"]:
                bad(f"{tag}: 사용 설명서에 스크롤 고정 안내 없음")
            else:
                ok(f"{tag}: 설정 → {g['label']} — 2공간 + 스크롤 고정 안내")
            if g and g["doc"] > g["w"] + 1:
                bad(f"{tag}: 설정 화면 가로 넘침")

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
            print()
        browser.close()

    print()
    print("PASS %d · FAIL %d" % (passes[0], len(fails)))
    if fails:
        print(f"FAILED {len(fails)}")
        for x in fails:
            print(" - " + x)
        return 1
    print("ALL v1.47 checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
