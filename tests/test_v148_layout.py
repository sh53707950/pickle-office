#!/usr/bin/env python3
"""v1.48 점검 — 8건 보완 (웹 전용).

로컬 index.html 을 실제 Chromium 으로 열고(firebase·RTDB 스텁) 화면을 그려 잰다.

1. 인용 ‘원글로 이동’ 스크롤 고정 충돌 수정 — 위쪽 옛 글을 읽는 중 인용 카드를 눌러도
   v1.47 앵커 보정이 되돌리지 않고 목표 원글 가운데로 이동·유지 (이동 중 새 글 도착에도)
2. 작업실 → 대회의실 이동 시 입력창 placeholder 잔류 수정
3. 참여자 닉네임 한 번 터치 → 입력창에 `@닉네임 ` 삽입 + 포커스·커서 끝 (중복 없음) — 대회의실·작업실 말풍선·댓글
4. 작업실 메시지 영역 좌·우 스와이프 → 인접 작업장 탭 이동 (세로·대각·글자 선택·가로 스크롤 무시)
5. 오피스맵 캘린더 삭제 → 「업데이트 예정」(office/updates) — 작업실 대메뉴 7종 기본 접힘 · 펼침 표시
6. 입력창 실시간 맞춤법·띄어쓰기 교정 칩 + 한 번 눌러 교정 + spellcheck="true" · URL·@멘션 제외
7. 알림 권한 보완 — alarmOn 기본 켜짐 + permission default 에서 버튼/첫 클릭으로 바로 요청
8. 버전·공지 — PO_VERSION 1.48 · sw.js pickle-office-v148 · PO_NOTICES 최상단 v1.48
+ v1.47 회귀(첫 입장 맨 아래 · 위로 스크롤 후 새 글 자리 고정 · ↓ 새 메시지 버튼)
+ 320·360·390px 라이트/다크 + PC(1280): 가로 넘침 없음 · JS/콘솔 오류 0

실행:  python3 tests/test_v148_layout.py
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

NOW = 1797613800000          # 2026-12-19 02:10 KST 부근

ASSISTANTS = {
    "orvia": {"name": "오르비아", "kind": "ai", "role": "총괄 비서", "order": 1, "emoji": "🟣"},
    "iruvia": {"name": "이루비아", "kind": "ai", "role": "현장 비서", "order": 2, "emoji": "🔵"},
    "owner": {"name": "대장", "kind": "human", "role": "대장", "order": 5, "emoji": "👑"},
}


def build_hall(n=28):
    out = {}
    for i in range(n):
        sid = "orvia" if i % 3 else "me"
        m = {
            "sid": sid,
            "name": "오르비아" if i % 3 else "대장",
            "emoji": "🟣" if i % 3 else "👑",
            "ts": NOW - (n - i) * 60000,
            "text": "%d번째 글 — 스크롤 위치와 인용 이동 시험용 본문입니다. 한 화면을 넘기도록 두세 줄 길이로 적습니다. "
                    "위쪽 글을 읽는 동안 새 글이 와도 보던 자리가 그대로여야 합니다." % i,
        }
        out["-h%03d" % i] = m
    out["-h020"]["replyTo"] = {"key": "-h004", "parent": "오르비아", "name": "오르비아",
                               "text": "4번째 원글 — 옛 글이고 지금은 화면 위로 지나갔습니다."}
    out["-h010"]["replies"] = {
        "-r010a": {"sid": "iruvia", "name": "이루비아", "emoji": "🔵", "ts": NOW - 100000,
                   "text": "10번째 글에 달린 댓글입니다. 닉네임을 누르면 @지정이 들어가요."},
        "-r010b": {"sid": "orvia", "name": "오르비아", "emoji": "🟣", "ts": NOW - 90000,
                   "text": "두 번째 댓글 — 오르비아가 답했어요."},
    }
    return out


def build_ai_room():
    out = {}
    for i in range(24):
        tab = ["general", "office", "smartt", "shop"][i % 4]
        m = {
            "sid": "iruvia" if i % 2 else "me",
            "name": "이루비아" if i % 2 else "대장",
            "emoji": "🔵" if i % 2 else "👑",
            "tab": tab,
            "ts": NOW - (24 - i) * 60000,
            "text": "%d번째 작업실 글 — 작업장 탭 %s. 스와이프로 옆 작업장을 넘길 수 있습니다." % (i, tab),
        }
        out["-a%03d" % i] = m
    out["-a011"]["replies"] = {
        "-ra01": {"sid": "orvia", "name": "오르비아", "emoji": "🟣", "ts": NOW - 50000,
                  "text": "작업실 댓글 — 오르비아가 남겼어요."}
    }
    return out


UPDATES = {
    "upd-smartt-v1114": {
        "id": "smartt-v1114", "menu": "smartt", "version": "v1.1.14", "title": "스마트T 차량 브리지 (폰·워치)",
        "when": "2026-12-19 03:00", "at": 1797616800000,
        "summary": "차량 단말 미연결(code=16) 알람을 30분마다 반복·워치에도 같은 알림, 안심구역 시동 상태별 기준, 모든 창 스크린샷 허용",
        "items": ["code=16 지속 끊김: 30분 간격 반복 알람 · 폰·워치 동일 알림", "모든 활성 창 스크린샷 허용"],
        "status": "예정", "ts": NOW - 1000, "updatedAt": NOW - 1000,
    },
    "upd-office-v149": {
        "id": "office-v149", "menu": "office", "version": "v1.49", "title": "총괄비서실 백그라운드 웹 푸시",
        "when": "예정 (시각 미정)",
        "summary": "탭을 닫거나 화면이 꺼져 있을 때도 새 메시지 알림을 받는 백그라운드 웹 푸시 (FCM VAPID 키·발송 트리거 준비 후)",
        "items": ["sw.js 백그라운드 푸시 수신 + Firebase VAPID 키 연결"],
        "status": "예정", "ts": NOW - 500, "updatedAt": NOW - 500,
    },
}

HALL = build_hall()
AIROOM = build_ai_room()
DB = {"office": {"messages": {"hall": HALL, "ai_room": AIROOM}, "updates": UPDATES}}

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

# 알림 권한 시험용 Notification 모의 객체 (기본 default)
NOTIF_MOCK = r"""
(function(){
  window.__PERM_REQ = 0;
  window.__NOTIFS = [];
  function N(title, opts){ window.__NOTIFS.push({ title: title, opts: opts }); }
  N.permission = 'default';
  N.requestPermission = function(cb){
    window.__PERM_REQ++;
    N.permission = 'granted';
    if(cb) try{ cb('granted'); }catch(e){}
    return Promise.resolve('granted');
  };
  try{ window.Notification = N; }catch(e){ window.__NOTIF_MOCK_ERR = String(e); }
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
  state.updates = a.db.office.updates || null;
  try{ localStorage.removeItem('po_lastSeen'); }catch(e){}
  workTab = 'general';
  state.room = 'hall';
  bindUnreadScroll(); bindScrollBottom(); bindChatResize();
  renderUpdates();
  setView('chat');
  renderChat();
  scrollChat();
}
"""

MEASURE = r"""() => {
  const box = document.querySelector('#chatBox');
  const br = box.getBoundingClientRect();
  const btn = document.querySelector('#scrollBottomBtn');
  const shown = btn ? getComputedStyle(btn).display !== 'none' : false;
  const out = {
    w: window.innerWidth, doc: document.documentElement.scrollWidth,
    gap: Math.round(chatGapOf(box)), top: Math.round(box.scrollTop),
    btn: { shown: shown, txt: btn ? String(btn.textContent || '').replace(/\s+/g, ' ').trim() : '' },
    room: state.room, view: state.view, workTab: workTab,
    wtCount: document.querySelectorAll('#workTabs .wtb').length,
    wtOn: document.querySelector('#workTabs').classList.contains('on'),
    ph: (document.querySelector('#msgInput') || {}).placeholder || '',
    pills: [].map.call(document.querySelectorAll('#roomPills .rpill'), b => b.getAttribute('data-room'))
  };
  out.bad = [];
  document.querySelectorAll('#view-chat *, #view-map *').forEach(el => {
    const r = el.getBoundingClientRect();
    if(!r.width && !r.height) return;
    if(el.closest('.wtabs') || el.closest('.chatbox') || el.closest('#chatSearch') || el.closest('.roompills') || el.closest('#view-map .noticelist')) return;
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
}
"""

ARRIVE = """(a) => {
  const cur = Object.assign({}, (window.__DB.office.messages[a.room] || {}));
  cur[a.key] = { sid: 'orvia', name: '오르비아', emoji: '🟣', ts: Date.now() + (a.delta || 1000),
                  tab: a.tab || undefined, text: a.text };
  window.__DB.office.messages[a.room] = cur;
  onRoomMessages(a.room, { val: function(){ return cur; } });
  return Object.keys(cur).length;
}
"""

# 인용 ‘원글로 이동’ 시험: -h020 말풍선이 화면 맨 위에 오도록 스크롤한 뒤 측정
PREP_QUOTE = """() => {
  const box = document.querySelector('#chatBox');
  const br = box.getBoundingClientRect();
  const n = document.getElementById('msg--h020');
  const r = n.getBoundingClientRect();
  chatSetTop(box, box.scrollTop + (r.top - br.top) - 6);
  return { top: Math.round(box.scrollTop), bq: !!n.querySelector('.bq') };
}
"""

QUOTE_STATE = """(id) => {
  const box = document.querySelector('#chatBox');
  const br = box.getBoundingClientRect();
  const n = document.getElementById(id);
  let off = null, top = null;
  if(n){ const r = n.getBoundingClientRect(); off = Math.round((r.top - br.top + r.height/2) - box.clientHeight/2); top = Math.round(r.top - br.top); }
  return { off: off, top: top, scrollTop: Math.round(box.scrollTop), jump: (typeof _chatJump !== 'undefined') && !!_chatJump,
           lock: !!_chatLock, gap: Math.round(chatGapOf(box)) };
}
"""

CLICK_QUOTE = """() => {
  const n = document.querySelector('#msg--h020 .bq');
  if(!n) return false;
  n.click();
  return true;
}
"""

# 터치 스와이프 시뮬레이션 (터치 이벤트를 실제로 디스패치)
SWIPE = """(o) => {
  const el = document.querySelector(o.sel || '#chatBox .msg .bubble') || document.querySelector('#chatBox');
  const r = el.getBoundingClientRect();
  const sx = r.left + Math.min(r.width - 8, Math.max(8, r.width * 0.5));
  const sy = r.top + Math.min(r.height - 4, Math.max(4, r.height * 0.5));
  function mk(type, x, y, active){
    const t = new Touch({ identifier: 1, target: el, clientX: x, clientY: y });
    const ev = new TouchEvent(type, { bubbles: true, cancelable: true, composed: true,
      touches: active ? [t] : [], targetTouches: active ? [t] : [], changedTouches: [t] });
    el.dispatchEvent(ev);
  }
  mk('touchstart', sx, sy, true);
  if(o.mid) mk('touchmove', sx + o.dx * 0.6, sy + o.dy * 0.6, true);
  mk('touchend', sx + o.dx, sy + o.dy, false);
  return { workTab: workTab, view: state.view, room: state.room };
}
"""

# 설정 화면 알림 카드 측정
SETTINGS_ALARM = """() => {
  setView('settings');
  const card = [].find.call(document.querySelectorAll('#settingsList .setcard'),
    c => ((c.querySelector('.setlb') || {}).textContent || '').indexOf('알람') === 0);
  if(!card) return null;
  const btn = card.querySelector('.notifperm');
  return {
    label: (card.querySelector('.setlb') || {}).textContent || '',
    notes: [].map.call(card.querySelectorAll('.setnote'), n => n.textContent).join(' | '),
    btn: btn ? btn.textContent : '',
    perm: poNotifyPermission()
  };
}
"""


def static_checks(bad, ok):
    src = HTML.read_text(encoding="utf-8")
    sw = SW.read_text(encoding="utf-8")
    if "var PO_VERSION = '1.48'" not in src:
        bad("정적: PO_VERSION 이 1.48 이 아님")
    else:
        ok("정적: PO_VERSION = 1.48")
    if "pickle-office-v148" not in sw:
        bad("정적: sw.js 캐시 이름이 pickle-office-v148 이 아님")
    else:
        ok("정적: sw.js 캐시 pickle-office-v148")
    start = src.index("var PO_NOTICES = [")
    head = src[start:start + 500]
    if "id: 'v148'" not in head:
        bad("정적: PO_NOTICES 최상단이 v1.48 이 아님")
    else:
        ok("정적: PO_NOTICES 최상단 v1.48")
    for needle, label in (
        ("function chatJumpLand", "인용·원글 이동 전용 스크롤(v1.48)"),
        ("function wtPlaceholderText", "방별 입력창 안내 문구"),
        ("function poMentionInsertName", "닉네임 → @지정"),
        ("function wtSwipeTry", "작업실 작업장 탭 스와이프"),
        ("function renderUpdates", "오피스맵 업데이트 예정 목록"),
        ("listenPath('office/updates'", "office/updates 실시간 구독"),
        ("function poSpellCheck", "실시간 맞춤법 검사"),
        ("function poNotifyRequest", "브라우저 알림 권한 바로 요청"),
    ):
        if needle not in src:
            bad("정적: %s 코드가 없음 (%s)" % (label, needle))
        else:
            ok("정적: %s — %s" % (label, needle))
    if 'id="weekCard"' in src or "주간 일정 리스트" in src or "캘린더 열기" in src:
        bad("정적: 오피스맵 캘린더(주간 일정 카드)가 아직 남아 있음")
    else:
        ok("정적: 오피스맵 캘린더 영역 삭제됨")
    if 'spellcheck="true"' in src and 'lang="ko"' in src:
        ok('정적: 입력창 spellcheck="true" · lang="ko"')
    else:
        bad('정적: 입력창 spellcheck="true" · lang="ko" 없음')
    # v1.47 구조 회귀(정적)
    for needle, label in (
        ("var CHAT_STICK_PX = 80", "맨 아래 판정 80px"),
        ("var CHAT_PIN_MS = 450", "따라 내려간 뒤 450ms 잠금"),
        ("function chatLockRecheck", "높이 변화 2차 보정"),
        ("function chatScrollSnap", "재렌더 전 위치 스냅숏"),
        ("function poChatCommit", "조각 일괄 교체"),
    ):
        if needle not in src:
            bad("정적(v1.47 회귀): %s 없음 (%s)" % (label, needle))
        else:
            ok("정적(v1.47 회귀): %s" % label)
    if "AI_ONLY_ROOMS = {ai_room:1}" in src and "messages:{hall:[], ai_room:[]}" in src:
        ok("정적: 2공간(대회의실·작업실) 구조 유지")
    else:
        bad("정적: 2공간 구조 이상")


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

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=EXE, args=["--no-sandbox"], env=env)
        targets = [(320, "light", True), (320, "dark", True), (360, "light", True), (360, "dark", True),
                   (390, "light", True), (390, "dark", True), (1280, "light", False)]

        for width, scheme, mobile in targets:
            tag = f"{width}px·{scheme}"
            ctx = browser.new_context(viewport={"width": width, "height": 800}, color_scheme=scheme,
                                      has_touch=mobile, is_mobile=mobile,
                                      device_scale_factor=2 if mobile else 1,
                                      timezone_id="Asia/Seoul", locale="ko-KR")
            ctx.add_init_script("window.__DB = %s;" % json.dumps(DB))
            ctx.add_init_script(STUB)
            ctx.add_init_script(NOTIF_MOCK)
            ctx.route(lambda url: ("gstatic" in url) or ("firebaseio" in url), lambda route: route.abort())

            def new_page():
                page = ctx.new_page()
                errors, cons = [], []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("console", lambda m: cons.append(m.text) if m.type == "error" else None)
                page.goto(HTML.as_uri())
                page.wait_for_timeout(700)
                page.evaluate(HIDE)
                page.wait_for_timeout(200)
                page.evaluate(SET_MEMBER, {"assistants": ASSISTANTS, "owner": True, "ai": False})
                page.evaluate(OPEN_ROOM, {"db": DB})
                page.wait_for_timeout(800)
                return page, errors, cons

            page, errors, cons = new_page()

            # ---------- 0. 첫 입장(맨 아래) · 레이아웃 ----------
            m = page.evaluate(MEASURE)
            if m["gap"] > 2:
                bad(f"{tag}: 첫 입장이 맨 아래가 아님 gap={m['gap']}")
            else:
                ok(f"{tag}: 첫 입장 — 맨 아래(gap {m['gap']}px)")
            if m["pills"] != ["hall", "ai_room"] or m["wtOn"]:
                bad(f"{tag}: 방 칩/작업장 탭 이상 pills={m['pills']} wtOn={m['wtOn']}")
            if m["doc"] > m["w"] + 1 or m["bad"]:
                bad(f"{tag}: 가로 넘침 doc={m['doc']} w={m['w']} {m['bad'][:3]}")
            else:
                ok(f"{tag}: 가로 넘침 없음")
            if m["ph"] != "메시지를 입력하세요":
                bad(f"{tag}: 대회의실 첫 placeholder 이상 '{m['ph']}'")

            # ---------- 1. 인용 ‘원글로 이동’ — 스크롤 고정 충돌 수정 ----------
            page.evaluate("() => { openReplies['-h020'] = false; chatRenderKeepPos(); }")
            page.wait_for_timeout(200)
            prep = page.evaluate(PREP_QUOTE)
            page.wait_for_timeout(200)
            before_q = page.evaluate(QUOTE_STATE, "msg--h004")
            if not prep["bq"]:
                bad(f"{tag}: 인용 카드(.bq) 없음")
            else:
                page.evaluate(CLICK_QUOTE)
                page.wait_for_timeout(120)
                # 이동 중 새 글이 도착해도 v1.47 앵커 보정이 끌어오면 안 된다
                page.evaluate(ARRIVE, {"room": "hall", "key": "-hQNEW1", "text": "원글로 이동 중 도착한 새 글", "delta": 5000})
                page.wait_for_timeout(500)
                q1 = page.evaluate(QUOTE_STATE, "msg--h004")
                if q1["off"] is None or abs(q1["off"]) > 30:
                    bad(f"{tag}: 원글로 이동 실패 — 목표 말풍선이 가운데가 아님 off={q1['off']} (before top={before_q['top']}, scrollTop {before_q['scrollTop']}→{q1['scrollTop']})")
                else:
                    ok(f"{tag}: 인용 ‘원글로 이동’ — 목표 원글 가운데(off {q1['off']}px) · 이동 중 새 글에도 유지")
                page.wait_for_timeout(1500)      # 이동 잠금(v1.48 1600ms) 종료 뒤
                q2 = page.evaluate(QUOTE_STATE, "msg--h004")
                if q2["off"] is None or abs(q2["off"]) > 3:
                    bad(f"{tag}: 이동 후 자리가 되돌아감/밀림 off={q2['off']} (q1 {q1['off']})")
                else:
                    ok(f"{tag}: 이동 끝난 뒤에도 목표 원글 가운데 유지(off {q2['off']}px)")
                # 이동이 끝난 뒤 새 글이 와도 보던 자리(원글) 고정
                page.evaluate(ARRIVE, {"room": "hall", "key": "-hQNEW2", "text": "원글로 이동 후 도착한 새 글", "delta": 7000})
                page.wait_for_timeout(800)
                q3 = page.evaluate(QUOTE_STATE, "msg--h004")
                if q3["top"] is None or abs(q3["top"] - q2["top"]) > 2:
                    bad(f"{tag}: 이동 후 새 글에 원글이 밀림 top {q2['top']}→{q3['top']} off {q2['off']}→{q3['off']}")
                else:
                    ok(f"{tag}: 이동 후 새 글에도 원글 화면 위치 고정(top {q3['top']}px)")

            # ---------- v1.47 회귀: 위로 스크롤 → 새 글에도 자리 고정 + ↓ 새 메시지 ----------
            page.evaluate("""() => { const b = document.querySelector('#chatBox');
              const prev = b.style.scrollBehavior; b.style.scrollBehavior = 'auto';
              b.scrollTop = b.scrollHeight; b.style.scrollBehavior = prev || ''; }""")
            page.wait_for_timeout(300)
            page.evaluate(SCROLL_UP, 650)
            page.wait_for_timeout(300)
            rb = page.evaluate(MEASURE)
            page.evaluate(ARRIVE, {"room": "hall", "key": "-hREG1", "text": "v1.47 회귀 — 위를 보는 중 새 글", "delta": 9000})
            page.wait_for_timeout(800)
            ra = page.evaluate(MEASURE)
            if rb["gap"] < 250:
                bad(f"{tag}: (v1.47 회귀) 위로 스크롤이 안 됨 gap={rb['gap']}")
            elif ra["gap"] <= rb["gap"] + 5:
                bad(f"{tag}: (v1.47 회귀) 새 글이 아래에 안 붙음 gap {rb['gap']}→{ra['gap']}")
            elif "새 메시지 1건" not in ra["btn"]["txt"] or not ra["btn"]["shown"]:
                bad(f"{tag}: (v1.47 회귀) ↓ 새 메시지 버튼 없음 {ra['btn']}")
            else:
                ok(f"{tag}: (v1.47 회귀) 위로 스크롤 후 새 글 — 자리 고정 + '{ra['btn']['txt']}'")
            page.click("#scrollBottomBtn")
            page.wait_for_timeout(700)

            # ---------- 3. 닉네임 한 번 터치 → @닉네임 지정 ----------
            page.evaluate("() => { const i = document.querySelector('#msgInput'); i.value = ''; autosizeMsg(); }")
            page.evaluate("""() => { const n = document.querySelector('#msg--h001 .mname'); n.click(); }""")
            page.wait_for_timeout(150)
            st = page.evaluate("""() => { const i = document.querySelector('#msgInput');
              return { v: i.value, focus: document.activeElement === i, ss: i.selectionStart, se: i.selectionEnd }; }""")
            if st["v"] != "@오르비아 " or not st["focus"] or st["ss"] != len("@오르비아 ") or st["se"] != len("@오르비아 "):
                bad(f"{tag}: 닉네임 한 번 클릭 → @지정 실패 {st}")
            else:
                ok(f"{tag}: 말풍선 닉네임 클릭 → '{st['v']}' · 포커스·커서 끝({st['ss']})")
            # 같은 닉네임 한 번 더 → 중복 없음
            page.evaluate("() => { document.querySelector('#msg--h001 .mname').click(); }")
            page.wait_for_timeout(120)
            v2 = page.evaluate("() => document.querySelector('#msgInput').value")
            if v2 != "@오르비아 ":
                bad(f"{tag}: 같은 닉네임 재클릭 시 중복됨 '{v2}'")
            else:
                ok(f"{tag}: 같은 닉네임 재클릭 — 중복 없이 그대로")
            # 다른 닉네임 클릭(-h003 은 대장) → 앞의 @지정을 새 닉네임으로 교체
            page.evaluate("() => { document.querySelector('#msg--h003 .mname').click(); }")
            page.wait_for_timeout(120)
            v3 = page.evaluate("() => document.querySelector('#msgInput').value")
            if v3 != "@대장 ":
                bad(f"{tag}: 다른 닉네임 클릭 시 @지정 교체 실패 '{v3}'")
            else:
                ok(f"{tag}: 다른 닉네임 클릭 → '{v3}' (앞 @지정 교체)")
            # 댓글 닉네임(.mrn) 클릭 → @지정 + 프로필 안 열림
            page.evaluate("() => { openReplies['-h010'] = true; chatRenderKeepPos(); }")
            page.wait_for_timeout(300)
            page.evaluate("() => { const n = document.querySelector('#msg--h010 .mrn'); if(n) n.click(); }")
            page.wait_for_timeout(150)
            mr = page.evaluate("""() => { const i = document.querySelector('#msgInput'); const pm = document.querySelector('#profileModal');
              return { v: i.value, focus: document.activeElement === i, prof: pm ? pm.classList.contains('on') : false }; }""")
            if mr["v"] != "@이루비아 " or not mr["focus"] or mr["prof"]:
                bad(f"{tag}: 댓글 닉네임 클릭 → @지정/프로필 이상 {mr}")
            else:
                ok(f"{tag}: 댓글 닉네임(.mrn) 클릭 → '{mr['v']}' · 프로필 안 열림")
            page.evaluate("() => { const i = document.querySelector('#msgInput'); i.value = ''; autosizeMsg(); openReplies['-h010'] = false; chatRenderKeepPos(); }")
            page.wait_for_timeout(200)

            # ---------- 2. 작업실 → 대회의실 placeholder 잔류 ----------
            page.click("#roomPills .rpill[data-room='ai_room']")
            page.wait_for_timeout(600)
            m = page.evaluate(MEASURE)
            if m["room"] != "ai_room" or m["ph"] != "‘일반/전체’ 작업장에 메시지":
                bad(f"{tag}: 작업실 진입 placeholder 이상 room={m['room']} ph='{m['ph']}'")
            elif not m["wtOn"] or m["wtCount"] != 7:
                bad(f"{tag}: 작업실 작업장 탭 이상 wt={m['wtCount']} on={m['wtOn']}")
            else:
                ok(f"{tag}: 작업실 진입 — placeholder '{m['ph']}' · 작업장 탭 7종")
            page.click("#workTabs .wtb[data-wt='smartt']")
            page.wait_for_timeout(500)
            ph2 = page.evaluate("() => document.querySelector('#msgInput').placeholder")
            if ph2 != "‘스마트T’ 작업장에 메시지":
                bad(f"{tag}: 작업장 탭 변경 후 placeholder '{ph2}'")
            page.click("#roomPills .rpill[data-room='hall']")
            page.wait_for_timeout(500)
            m = page.evaluate(MEASURE)
            if m["room"] != "hall" or m["ph"] != "메시지를 입력하세요" or m["wtOn"]:
                bad(f"{tag}: 대회의실 복귀 후 placeholder 잔류 room={m['room']} ph='{m['ph']}' wtOn={m['wtOn']}")
            else:
                ok(f"{tag}: 작업실 → 대회의실 복귀 — placeholder 즉시 '메시지를 입력하세요' · 작업장 탭 숨김")

            # ---------- 4. 작업실 스와이프로 작업장 탭 이동 ----------
            page.click("#roomPills .rpill[data-room='ai_room']")
            page.wait_for_timeout(500)
            page.click("#workTabs .wtb[data-wt='general']")
            page.wait_for_timeout(500)
            # 왼쪽으로 밀면 다음 작업장(office)
            s1 = page.evaluate(SWIPE, {"dx": -120, "dy": 8, "mid": True})
            page.wait_for_timeout(500)
            m = page.evaluate(MEASURE)
            if m["workTab"] != "office" or m["view"] != "chat" or m["room"] != "ai_room":
                bad(f"{tag}: 작업실 왼쪽 스와이프 → 다음 작업장 실패 tab={m['workTab']} view={m['view']} s={s1}")
            else:
                ok(f"{tag}: 작업실 왼쪽 스와이프 → ‘총괄비서실’(office) 작업장")
            # 오른쪽으로 밀면 이전 작업장(general)
            page.evaluate(SWIPE, {"dx": 130, "dy": 6, "mid": True})
            page.wait_for_timeout(500)
            m = page.evaluate(MEASURE)
            if m["workTab"] != "general":
                bad(f"{tag}: 작업실 오른쪽 스와이프 → 이전 작업장 실패 tab={m['workTab']}")
            else:
                ok(f"{tag}: 작업실 오른쪽 스와이프 → ‘일반/전체’(general) 작업장")
            # 세로 스크롤은 무시
            page.evaluate(SWIPE, {"dx": -14, "dy": -140, "mid": True})
            page.wait_for_timeout(250)
            m = page.evaluate(MEASURE)
            if m["workTab"] != "general":
                bad(f"{tag}: 세로 스와이프인데 탭이 바뀜 tab={m['workTab']}")
            else:
                ok(f"{tag}: 세로 스와이프 — 작업장 탭 그대로")
            # 대각선(각도 임계) 무시
            page.evaluate(SWIPE, {"dx": -90, "dy": -80, "mid": True})
            page.wait_for_timeout(250)
            m = page.evaluate(MEASURE)
            if m["workTab"] != "general":
                bad(f"{tag}: 대각선 스와이프인데 탭이 바뀜 tab={m['workTab']}")
            else:
                ok(f"{tag}: 대각선 스와이프(|dx|≤|dy|×1.6) — 작업장 탭 그대로")
            # 글자가 선택된 상태에서는 무시
            # (터치 기기에서 .bubble 은 user-select:none 이라 선택 시험용 글자 노드를 따로 만든다)
            sel_ok = page.evaluate("""() => {
              const pr = document.createElement('div'); pr.id = 'selprobe';
              pr.style.cssText = 'position:fixed;left:0;top:0;user-select:text;-webkit-user-select:text;opacity:.01';
              pr.textContent = '가나다라마바사 선택 시험용 글자';
              document.body.appendChild(pr);
              const r = document.createRange(); r.selectNodeContents(pr);
              const s = window.getSelection(); s.removeAllRanges(); s.addRange(r);
              return String(s).length > 0;
            }""")
            page.wait_for_timeout(80)
            page.evaluate(SWIPE, {"dx": -130, "dy": 5, "mid": True})
            page.wait_for_timeout(250)
            m = page.evaluate(MEASURE)
            page.evaluate("""() => { try{ window.getSelection().removeAllRanges(); }catch(e){} const pr = document.getElementById('selprobe'); if(pr) pr.remove(); }""")
            if m["workTab"] != "general" or not sel_ok:
                bad(f"{tag}: 글자 선택 중 스와이프가 탭을 바꿈 tab={m['workTab']} sel={sel_ok}")
            else:
                ok(f"{tag}: 글자 선택 중 스와이프 — 무시(탭 그대로)")
            # 맨 끝(마케팅)에서 더 밀면 그대로
            page.click("#workTabs .wtb[data-wt='marketing']")
            page.wait_for_timeout(450)
            page.evaluate(SWIPE, {"dx": -140, "dy": 5, "mid": True})
            page.wait_for_timeout(250)
            m = page.evaluate(MEASURE)
            if m["workTab"] != "marketing":
                bad(f"{tag}: 맨 끝 작업장에서 더 밀었는데 바뀜 tab={m['workTab']}")
            else:
                ok(f"{tag}: 맨 끝(마케팅·수익화)에서 더 밀면 그대로")
            # 대회의실로 돌아가면 스와이프는 기존 화면 탭 이동(작업장 탭과 무관)
            page.click("#roomPills .rpill[data-room='hall']")
            page.wait_for_timeout(450)

            # ---------- 5. 오피스맵 캘린더 → 업데이트 예정 ----------
            page.evaluate("() => { setView('map'); }")
            page.wait_for_timeout(500)
            u0 = page.evaluate("""() => {
              const wrap = document.getElementById('updList');
              const card = document.getElementById('updCard');
              const groups = [].map.call(wrap.querySelectorAll('.upd-menu'), b => ({
                menu: b.closest('.upd-group').getAttribute('data-menu'),
                label: (b.querySelector('.upd-lb') || {}).textContent || '',
                n: (b.querySelector('.upd-n') || {}).textContent || '',
                exp: b.getAttribute('aria-expanded')
              }));
              const opened = [].filter.call(wrap.querySelectorAll('.upd-items'), p => !p.hidden).length;
              return { week: !!document.getElementById('weekCard'), card: !!card,
                       groups: groups, opened: opened,
                       text: (document.getElementById('view-map') || {}).textContent || '',
                       doc: document.documentElement.scrollWidth, w: window.innerWidth };
            }""")
            labels = [g["label"] for g in u0["groups"]]
            expect_labels = ["일반/전체", "총괄비서실", "스마트T", "올인원", "쇼핑몰·자사몰", "체험단·무료응모", "마케팅·수익화"]
            if u0["week"] or "주간 일정 리스트" in u0["text"] or "캘린더 열기" in u0["text"]:
                bad(f"{tag}: 오피스맵에 캘린더가 남아 있음 week={u0['week']}")
            elif not u0["card"]:
                bad(f"{tag}: 업데이트 예정 카드 없음")
            elif labels != expect_labels:
                bad(f"{tag}: 업데이트 대메뉴 7종 순서/이름 이상 {labels}")
            elif any(g["exp"] != "false" for g in u0["groups"]) or u0["opened"] != 0:
                bad(f"{tag}: 대메뉴가 기본 접힘이 아님 {u0['groups']}")
            elif u0["groups"][1]["n"] != "1" or u0["groups"][2]["n"] != "1":
                bad(f"{tag}: 대메뉴 개수 배지 이상 {[(g['menu'], g['n']) for g in u0['groups']]}")
            else:
                ok(f"{tag}: 오피스맵 — 캘린더 삭제 · 「업데이트 예정」 대메뉴 7종 기본 접힘(배지 office 1·smartt 1)")
            if u0["doc"] > u0["w"] + 1:
                bad(f"{tag}: 오피스맵 가로 넘침 doc={u0['doc']} w={u0['w']}")
            # 스마트T 펼침
            page.evaluate("() => { document.querySelector('.upd-group[data-menu=\"smartt\"] .upd-menu').click(); }")
            page.wait_for_timeout(250)
            st1 = page.evaluate("""() => {
              const g = document.querySelector('.upd-group[data-menu=\"smartt\"]');
              const p = g.querySelector('.upd-items');
              return { hidden: p.hidden, exp: g.querySelector('.upd-menu').getAttribute('aria-expanded'),
                       text: p.textContent.replace(/\\s+/g, ' ').trim(),
                       item: p.querySelector('.upd-item') ? p.querySelector('.upd-item').innerText.replace(/\\s+/g, ' ').trim() : '',
                       others: [].filter.call(document.querySelectorAll('.upd-items'), x => !x.hidden).length };
            }""")
            if st1["hidden"] or st1["exp"] != "true" or st1["others"] != 1:
                bad(f"{tag}: 스마트T 대메뉴 펼침 이상 {st1}")
            elif "v1.1.14" not in st1["item"] or "2026-12-19 03:00" not in st1["item"] or "code=16" not in st1["item"]:
                bad(f"{tag}: 스마트T 예정 항목(버전·예정 시각·요약) 표시 이상 '{st1['item'][:160]}'")
            else:
                ok(f"{tag}: 스마트T 펼침 — v1.1.14 · 2026-12-19 03:00 · 요약/항목 표시")
            # 총괄비서실 펼침 → v1.49 백그라운드 웹 푸시
            page.evaluate("() => { document.querySelector('.upd-group[data-menu=\"office\"] .upd-menu').click(); }")
            page.wait_for_timeout(200)
            st2 = page.evaluate("""() => { const p = document.querySelector('.upd-group[data-menu=\"office\"] .upd-items');
              return p.hidden ? '' : p.innerText.replace(/\\s+/g, ' ').trim(); }""")
            if "v1.49" not in st2 or "백그라운드 웹 푸시" not in st2 or "예정" not in st2:
                bad(f"{tag}: 총괄비서실 v1.49 항목 이상 '{st2[:160]}'")
            else:
                ok(f"{tag}: 총괄비서실 펼침 — v1.49 백그라운드 웹 푸시 예정")
            # 빈 대메뉴 → 안내
            page.evaluate("() => { document.querySelector('.upd-group[data-menu=\"allinone\"] .upd-menu').click(); }")
            page.wait_for_timeout(200)
            st3 = page.evaluate("""() => { const p = document.querySelector('.upd-group[data-menu=\"allinone\"] .upd-items');
              return { hidden: p.hidden, txt: p.innerText.trim() }; }""")
            if st3["hidden"] or "예정된 업데이트가 없어요" not in st3["txt"]:
                bad(f"{tag}: 빈 대메뉴 안내 이상 {st3}")
            else:
                ok(f"{tag}: 빈 대메뉴(allinone) 펼침 — '예정된 업데이트가 없어요.'")
            # 다시 눌러 접힘
            page.evaluate("() => { document.querySelector('.upd-group[data-menu=\"smartt\"] .upd-menu').click(); }")
            page.wait_for_timeout(150)
            closed = page.evaluate("() => document.querySelector('.upd-group[data-menu=\"smartt\"] .upd-items').hidden")
            if not closed:
                bad(f"{tag}: 대메뉴 다시 눌러도 접히지 않음")
            # 실시간 갱신 경로(새 업데이트 추가 → 바로 목록에)
            page.evaluate("""() => {
              window.__DB.office.updates['upd-trial-new'] = { id:'trial-new', menu:'trial', version:'v1.0.0', title:'체험단 자동 정리', when:'2026-12-21 02:00', summary:'새 업데이트 요약', ts: Date.now() };
              state.updates = window.__DB.office.updates; renderUpdates();
            }""")
            page.wait_for_timeout(200)
            st4 = page.evaluate("""() => { const g = document.querySelector('.upd-group[data-menu=\"trial\"]');
              return { n: (g.querySelector('.upd-n') || {}).textContent || '', hidden: g.querySelector('.upd-items').hidden }; }""")
            if st4["n"] != "1" or not st4["hidden"]:
                bad(f"{tag}: 새 업데이트 추가 반영 이상 {st4}")
            else:
                ok(f"{tag}: 새 업데이트 추가 → 해당 대메뉴 배지 1 · 기본 접힘 유지")
            if width == 390 and scheme == "light":
                page.screenshot(path=str(SHOTS / f"v148-map-{width}-{scheme}.png"), full_page=False)
            page.evaluate("""() => { window.__DB.office.updates['upd-trial-new'] && delete window.__DB.office.updates['upd-trial-new'];
              state.updates = window.__DB.office.updates; renderUpdates(); setView('chat'); }""")
            page.wait_for_timeout(400)

            # ---------- 6. 실시간 맞춤법·띄어쓰기 교정 칩 ----------
            page.fill("#msgInput", "이거 되요 몇일 걸려요")
            page.wait_for_timeout(200)
            sp = page.evaluate("""() => {
              const bar = document.getElementById('spellBar');
              return { hidden: bar.hidden, chips: [].map.call(bar.querySelectorAll('.spell-chip'), b => b.innerText.replace(/\\s+/g, ' ').trim()),
                       attr: document.querySelector('#msgInput').getAttribute('spellcheck'),
                       lang: document.querySelector('#msgInput').getAttribute('lang') };
            }""")
            joined = " | ".join(sp["chips"])
            if sp["hidden"] or "되요" not in joined or "돼요" not in joined or "몇일" not in joined or "며칠" not in joined:
                bad(f"{tag}: 맞춤법 교정 칩 이상 {sp}")
            elif sp["attr"] != "true" or sp["lang"] != "ko":
                bad(f"{tag}: spellcheck/lang 속성 이상 {sp}")
            else:
                ok(f"{tag}: 맞춤법 칩 표시 — {sp['chips']}")
            # 첫 번째 칩(되요→돼요) 클릭 → 한 번에 교정
            page.evaluate("""() => { const chips = document.querySelectorAll('#spellBar .spell-chip');
              for(const c of chips){ if(c.innerText.indexOf('되요') !== -1){ c.click(); break; } } }""")
            page.wait_for_timeout(200)
            v1 = page.evaluate("() => document.querySelector('#msgInput').value")
            if v1 != "이거 돼요 몇일 걸려요":
                bad(f"{tag}: 교정 칩 클릭 결과 이상 '{v1}'")
            else:
                ok(f"{tag}: 칩 한 번 클릭 → '이거 돼요 몇일 걸려요'")
            # 남은 칩(몇일→며칠) 클릭 → 모두 고친 뒤 칩 숨김
            page.evaluate("""() => { const c = document.querySelector('#spellBar .spell-chip'); if(c) c.click(); }""")
            page.wait_for_timeout(200)
            v2 = page.evaluate("() => document.querySelector('#msgInput').value")
            hidden2 = page.evaluate("() => document.getElementById('spellBar').hidden")
            if v2 != "이거 돼요 며칠 걸려요" or not hidden2:
                bad(f"{tag}: 남은 칩 교정/숨김 이상 '{v2}' hidden={hidden2}")
            else:
                ok(f"{tag}: 남은 칩 교정 → '이거 돼요 며칠 걸려요' · 칩 숨김")
            # 띄어쓰기 규칙
            page.fill("#msgInput", "이건 할수있다 좀더 확인해줄께")
            page.wait_for_timeout(200)
            chips2 = page.evaluate("() => [].map.call(document.querySelectorAll('#spellBar .spell-chip'), b => b.innerText.replace(/\\s+/g, ' ').trim())")
            j2 = " | ".join(chips2)
            if "할 수 있" not in j2 or "좀 더" not in j2 or "줄게" not in j2:
                bad(f"{tag}: 띄어쓰기·맞춤법 칩 누락 {chips2}")
            else:
                ok(f"{tag}: 띄어쓰기·맞춤법 칩 — {chips2}")
            # 모두 눌러 고치면 문장이 올바르게
            for _ in range(5):
                has = page.evaluate("""() => { const c = document.querySelector('#spellBar .spell-chip'); if(!c) return false; c.click(); return true; }""")
                page.wait_for_timeout(120)
                if not has:
                    break
            v3 = page.evaluate("() => document.querySelector('#msgInput').value")
            if v3 != "이건 할 수 있다 좀 더 확인해줄게":
                bad(f"{tag}: 연속 교정 결과 이상 '{v3}'")
            else:
                ok(f"{tag}: 칩 연속 교정 → '이건 할 수 있다 좀 더 확인해줄게'")
            # URL·@멘션·백틱 코드는 검사에서 제외
            page.fill("#msgInput", "@오르비아 https://example.com/되요 `몇일` 확인")
            page.wait_for_timeout(200)
            ex = page.evaluate("() => ({ hidden: document.getElementById('spellBar').hidden, n: document.querySelectorAll('#spellBar .spell-chip').length })")
            if not ex["hidden"] or ex["n"] != 0:
                bad(f"{tag}: URL·멘션·코드까지 맞춤법 검출됨 {ex}")
            else:
                ok(f"{tag}: URL·@멘션·백틱 코드는 맞춤법 검사 제외")
            if width == 390 and scheme == "light":
                page.fill("#msgInput", "이거 되요 몇일 걸려요")
                page.wait_for_timeout(200)
                page.screenshot(path=str(SHOTS / f"v148-spell-{width}-{scheme}.png"), full_page=False)
            page.evaluate("() => { const i = document.querySelector('#msgInput'); i.value = ''; autosizeMsg(); }")
            page.wait_for_timeout(150)

            # ---------- 3b. 작업실에서도 닉네임·댓글 @지정 ----------
            page.click("#roomPills .rpill[data-room='ai_room']")
            page.wait_for_timeout(500)
            page.click("#workTabs .wtb[data-wt='general']")
            page.wait_for_timeout(400)
            page.evaluate("() => { document.querySelector('#msg--a000 .mname').click(); }")
            page.wait_for_timeout(150)
            wa = page.evaluate("() => document.querySelector('#msgInput').value")
            if wa != "@대장 ":
                bad(f"{tag}: 작업실 말풍선 닉네임 클릭 결과 '{wa}'")
            else:
                ok(f"{tag}: 작업실 말풍선 닉네임 클릭 → '{wa}'")
            page.evaluate("() => { const i = document.querySelector('#msgInput'); i.value=''; autosizeMsg(); }")
            page.click("#roomPills .rpill[data-room='hall']")
            page.wait_for_timeout(400)

            # ---------- 7. 알림 권한 보완 ----------
            # (a) 설정의 알람 카드 — permission default 에서 바로 요청 버튼
            page.evaluate("() => { window.__PERM_REQ = 0; Notification.permission = 'default'; }")
            set1 = page.evaluate(SETTINGS_ALARM)
            if not set1 or not set1["btn"]:
                bad(f"{tag}: 설정 알람 카드에 알림 권한 버튼이 없음 {set1}")
            elif "권한" not in set1["btn"] or "허용" not in set1["btn"]:
                bad(f"{tag}: 알림 권한 버튼 문구 이상 '{set1['btn']}'")
            else:
                ok(f"{tag}: 설정 → 알람 ON/OFF — permission default 에서 '{set1['btn']}' 버튼 표시")
            page.click("#settingsList .notifperm")
            page.wait_for_timeout(400)
            req = page.evaluate("() => ({ n: window.__PERM_REQ, perm: Notification.permission })")
            set2 = page.evaluate(SETTINGS_ALARM)
            if req["n"] != 1 or req["perm"] != "granted":
                bad(f"{tag}: 알림 권한 버튼 클릭 → 요청 안 됨 {req}")
            elif set2 and set2["btn"]:
                bad(f"{tag}: 권한 허용 뒤에도 버튼이 남음")
            else:
                ok(f"{tag}: 버튼 한 번 클릭 → 권한 요청 1회 · granted → 버튼 사라지고 허용 안내")
            # (b) 입장 뒤 첫 클릭에 권한 요청 (새 페이지)
            page2, errors2, cons2 = new_page()
            page2.evaluate("() => { window.__PERM_REQ = 0; Notification.permission = 'default'; }")
            page2.wait_for_timeout(150)
            page2.click("#chatBox")
            page2.wait_for_timeout(350)
            r2 = page2.evaluate("() => ({ n: window.__PERM_REQ, perm: Notification.permission })")
            if r2["n"] != 1 or r2["perm"] != "granted":
                bad(f"{tag}: 입장 뒤 첫 클릭에 알림 권한 요청이 안 됨 {r2}")
            else:
                ok(f"{tag}: 입장 뒤 첫 클릭 → 알림 권한 요청 1회(스위치 조작 불필요)")
            if errors2:
                bad(f"{tag}: (첫 클릭 페이지) JS 오류 {errors2[:2]}")
            page2.close()
            # 알람 스위치를 꺼 두면 첫 클릭으로 권한을 묻지 않는다
            page3, errors3, cons3 = new_page()
            page3.evaluate("() => { window.__PERM_REQ = 0; Notification.permission = 'default'; alarmOn = false; }")
            page3.wait_for_timeout(150)
            page3.click("#chatBox")
            page3.wait_for_timeout(300)
            r3 = page3.evaluate("() => window.__PERM_REQ")
            if r3 != 0:
                bad(f"{tag}: 알람 꺼짐 상태인데 첫 클릭에 권한 요청함 {r3}")
            page3.close()
            page.evaluate("() => { setView('chat'); }")
            page.wait_for_timeout(300)

            if width == 390 and scheme == "light":
                page.screenshot(path=str(SHOTS / f"v148-hall-{width}-{scheme}.png"), full_page=False)

            if errors:
                bad(f"{tag}: 페이지 JS 오류 {errors[:2]}")
            else:
                ok(f"{tag}: JS 오류 없음")
            real = [c for c in cons if not any(k in c for k in
                    ("ERR_FAILED", "ERR_BLOCKED", "net::", "Failed to load resource", "firebase"))]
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
        print("FAILED %d" % len(fails))
        for x in fails:
            print(" - " + x)
        return 1
    print("ALL v1.48 checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
