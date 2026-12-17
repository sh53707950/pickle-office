#!/usr/bin/env python3
"""v1.44 점검 — AI비서 전용방 작업장 탭 + 체험단 마감+7일 발표미확인 → [완료] 보관.

로컬 index.html 을 실제 Chromium 으로 열고(firebase·RTDB 스텁) 화면을 그려 잰다.
- 작업장 탭: ai_room 에서만 보이는 7개 탭(general·office·smartt·allinone·shop·trial·marketing),
             탭 선택 시 그 작업장 글만, '일반/전체'는 전부, 탭별 새 글 배지, 작성 시 tab 필드 기록
- 체험단: 발표일 미확인 + 마감+7일 경과(신청 건)만 [완료]로 이동(삭제 0건), 값 보존,
          발표일 유효·후보/미신청·마감 미확인 건은 그대로, [완료] 탭에서 보관 표시·되돌리기
- 320·360·390px 라이트/다크: 가로 넘침 없음 · JS/콘솔 오류 0

실행:  python3 tests/test_v144_layout.py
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

NOW = 1797505900000          # 2026-12-17 20:11 KST 부근
D = 86400000

ASSISTANTS = {
    "orvia": {"name": "오르비아", "kind": "ai", "role": "총괄 비서", "order": 1, "emoji": "🟣"},
    "iruvia": {"name": "이루비아", "kind": "ai", "role": "현장 비서", "order": 2, "emoji": "🔵"},
    "owner": {"name": "대장", "kind": "human", "role": "대장", "order": 5, "emoji": "👑"},
}

WT_IDS = ["general", "office", "smartt", "allinone", "shop", "trial", "marketing"]

MESSAGES = [
    {"__key": "-m1", "sid": "me", "name": "대장", "emoji": "👑", "ts": NOW - 5000, "text": "일반 글입니다"},
    {"__key": "-m2", "sid": "orvia", "name": "오르비아", "emoji": "🟣", "ts": NOW - 4000, "text": "스마트T 점검 결과", "tab": "smartt"},
    {"__key": "-m3", "sid": "iruvia", "name": "이루비아", "emoji": "🔵", "ts": NOW - 3000, "text": "쿠팡 상세페이지", "tab": "shop"},
    {"__key": "-m4", "sid": "orvia", "name": "오르비아", "emoji": "🟣", "ts": NOW - 2000, "text": "클립 수익 정리", "tab": "marketing"},
    {"__key": "-m5", "sid": "iruvia", "name": "이루비아", "emoji": "🔵", "ts": NOW - 1000, "text": "체험단 응모 결과", "tab": "trial"},
]

# ---- 체험단 ----
def trial(key, title, status="진행중", result="대기", announce="미확인", due="2026-12-20", **kw):
    t = {"platform": "11번가", "title": title, "status": status, "result": result,
         "announce": announce, "due": due, "applied": "2026-11-20"}
    t.update(kw)
    return key, t

T = dict([
    trial("a1", "미확인-마감8일지남", status="신청완료", result="대기", due="2026-12-09", announce="미확인"),
    trial("a2", "미확인-마감7일째", status="신청완료", result="대기", due="2026-12-10", announce="미확인"),
    trial("a3", "미공개-오래됨", status="진행중", result="대기", due="2026-11-01", announce="미공개"),
    trial("a4", "빈값-오래됨", status="진행중", result="대기", due="2026-11-01", announce=""),
    trial("a5", "후보-오래됨", status="후보", result="미신청", due="2026-11-01", announce="미확인"),
    trial("a6", "발표일있음-오래됨", status="신청완료", result="대기", due="2026-11-01", announce="2026-11-05"),
    trial("a7", "마감미확인", status="진행중", result="대기", due="", announce="미확인"),
    trial("a8", "완료건", status="완료", result="당첨", due="2026-11-01", announce="미확인", completedAt=NOW - 5 * D),
])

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

SET_OWNER = """(a) => {
  state.isOwner = true;
  state.isApproved = true;
  state.assistants = a.assistants;
  state.selfProfile = { name: '대장' };
  state.sender = 'me';
  state.room = 'ai_room';
  poDeviceId = function(){ return a.uid; };
}
"""

OPEN_AI_ROOM = """(a) => {
  state.messages = { hall: [ { __key:'-h1', sid:'orvia', name:'오르비아', ts: %d, text:'대회의실 글' } ], ai_room: a.messages };
  state.room = 'ai_room';
  try{ localStorage.removeItem('po_wtSeen'); }catch(e){}
  setView('chat');
  renderChat();
}""" % (NOW - 6000)

MEASURE_WT = r"""() => {
  const q = s => document.querySelector(s);
  const wrap = q('#workTabs');
  const out = { w: window.innerWidth, doc: document.documentElement.scrollWidth };
  out.visible = !!wrap && wrap.classList.contains('on');
  out.ids = wrap ? [].map.call(wrap.querySelectorAll('.wtb'), b => b.getAttribute('data-wt')) : [];
  out.labels = wrap ? [].map.call(wrap.querySelectorAll('.wtb .wt-lb'), b => b.textContent.trim()) : [];
  out.active = wrap ? ((wrap.querySelector('.wtb.on') || {}).getAttribute ? wrap.querySelector('.wtb.on').getAttribute('data-wt') : null) : null;
  out.badges = wrap ? [].map.call(wrap.querySelectorAll('.wtb'), b => {
    const n = b.querySelector('.wtc'); return n ? (b.getAttribute('data-wt') + ':' + n.textContent.trim()) : null;
  }).filter(Boolean) : [];
  out.bubbles = document.querySelectorAll('#chatBox .msg').length;
  out.texts = [].map.call(document.querySelectorAll('#chatBox .msg .bubble'), b => b.textContent.trim()).filter(t => t && t.indexOf('이전 대화') < 0);
  out.chips = [].map.call(document.querySelectorAll('#chatBox .mwt'), e => e.textContent.trim());
  out.placeholder = (q('#msgInput') || {}).placeholder || '';
  out.tabScroll = wrap ? { sw: wrap.scrollWidth, cw: wrap.clientWidth } : null;
  out.bad = [];
  document.querySelectorAll('#view-chat *').forEach(el => {
    const r = el.getBoundingClientRect();
    if(!r.width && !r.height) return;
    if(el.closest('.wtabs') || el.closest('.chatbox') || el.closest('#chatSearch')) return;
    if(r.right > window.innerWidth + 1 || r.left < -1) out.bad.push((el.className || el.tagName) + '@' + Math.round(r.right));
  });
  return out;
}
"""

MEASURE_TR = r"""() => {
  const q = s => document.querySelector(s);
  const out = { w: window.innerWidth, doc: document.documentElement.scrollWidth };
  out.cards = [].map.call(document.querySelectorAll('#trList > .trcard'), c => ({
    title: (c.querySelector('.trtitle') || {}).textContent || '',
    tags: [].map.call(c.querySelectorAll('.trtag'), t => t.textContent.trim()),
    meta: [].map.call(c.querySelectorAll('.trmeta'), m => m.textContent.trim()),
    revert: !!c.querySelector('.trmore')
  }));
  out.statDone = (q('#trCDone') || {}).textContent;
  out.bad = [];
  document.querySelectorAll('#view-trials *').forEach(el => {
    const r = el.getBoundingClientRect();
    if(!r.width && !r.height) return;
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

    def new_page(ctx):
        page = ctx.new_page()
        errors, cons = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: cons.append(m.text) if m.type == "error" else None)
        page.goto(HTML.as_uri())
        page.wait_for_timeout(800)
        page.evaluate(HIDE)
        page.wait_for_timeout(500)
        page.evaluate(HIDE)
        page.evaluate(SET_OWNER, {"assistants": ASSISTANTS, "uid": "uA1"})
        return page, errors, cons

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=EXE, args=["--no-sandbox"], env=env)
        for width, scheme in ((320, "light"), (320, "dark"), (360, "light"), (360, "dark"),
                              (390, "light"), (390, "dark")):
            tag = f"{width}px·{scheme}"
            ctx = browser.new_context(viewport={"width": width, "height": 820}, color_scheme=scheme,
                                      has_touch=True, is_mobile=True, device_scale_factor=2,
                                      timezone_id="Asia/Seoul", locale="ko-KR")
            ctx.add_init_script("window.__DB = {};")
            ctx.add_init_script(STUB)
            ctx.route(lambda url: ("gstatic" in url) or ("firebaseio" in url), lambda route: route.abort())
            page, errors, cons = new_page(ctx)

            # ---------- 작업장 탭 ----------
            page.evaluate(OPEN_AI_ROOM, {"messages": MESSAGES})
            page.wait_for_timeout(400)
            m = page.evaluate(MEASURE_WT)
            if not m["visible"]:
                bad(f"{tag}: AI비서 전용방에서 작업장 탭이 보이지 않음")
            elif m["ids"] != WT_IDS:
                bad(f"{tag}: 탭 ID/순서 이상 {m['ids']}")
            else:
                ok(f"{tag}: 작업장 탭 7개 — {', '.join(m['labels'])}")
            if m["bubbles"] != 5:
                bad(f"{tag}: '일반/전체'에서 글이 {m['bubbles']}건만 보임 (5건 기대) {m['texts']}")
            elif sorted(m["chips"]) != sorted(["스마트T", "쇼핑몰·자사몰", "마케팅·수익화", "체험단·무료응모"]):
                bad(f"{tag}: 말풍선 작업장 이름표 이상 {m['chips']}")
            else:
                ok(f"{tag}: '일반/전체' — 전체 5건 + 작업장 이름표 4개")
            if m["doc"] > m["w"] + 1 or m["bad"]:
                bad(f"{tag}: 채팅 화면 가로 넘침 doc={m['doc']} w={m['w']} {m['bad'][:4]}")
            else:
                ok(f"{tag}: 채팅 화면 가로 넘침 없음 (탭 줄 가로 스크롤 {m['tabScroll']})")
            page.screenshot(path=str(SHOTS / f"v144-wt-general-{width}-{scheme}.png"), full_page=True)

            # 탭 선택 → 그 작업장 글만
            page.click("#workTabs .wtb[data-wt='smartt']")
            page.wait_for_timeout(300)
            m2 = page.evaluate(MEASURE_WT)
            if m2["active"] != "smartt":
                bad(f"{tag}: 탭을 눌러도 선택이 바뀌지 않음 active={m2['active']}")
            elif m2["bubbles"] != 1 or m2["texts"] != ["스마트T 점검 결과"]:
                bad(f"{tag}: '스마트T' 탭에 글이 {m2['bubbles']}건 {m2['texts']}")
            elif "스마트T" not in m2["placeholder"]:
                bad(f"{tag}: 입력창 안내문이 작업장과 다름 '{m2['placeholder']}'")
            else:
                ok(f"{tag}: '스마트T' 탭 — 1건만 표시 · 입력창 '{m2['placeholder']}'")
            page.screenshot(path=str(SHOTS / f"v144-wt-smartt-{width}-{scheme}.png"), full_page=True)

            # 작성 → tab 필드 기록
            page.click("#workTabs .wtb[data-wt='shop']")
            page.wait_for_timeout(200)
            page.fill("#msgInput", "쿠팡 상세페이지 보완 요청")
            page.click("#sendBtn")
            page.wait_for_timeout(500)
            w = page.evaluate("() => (window.__WRITES || []).filter(x => x.op === 'push' && String(x.path).indexOf('office/messages/ai_room') === 0)")
            if not w or (w[-1]["val"] or {}).get("tab") != "shop":
                bad(f"{tag}: 작성 글에 tab='shop' 이 기록되지 않음 {w[-1] if w else None}")
            else:
                ok(f"{tag}: 작성 글에 tab='shop' 자동 기록 · 본문 '{w[-1]['val'].get('text')}'")

            # 탭별 새 글 배지 — marketing 만 지난 확인 시각으로 두고 새 글 1건
            page.evaluate("""(now) => {
              var m = JSON.parse(localStorage.getItem('po_wtSeen') || '{}');
              m['marketing'] = now - 2500;      // -m4(NOW-2000) 는 새 글
              m['trial'] = now - 1500;          // -m5(NOW-1000) 도 새 글
              localStorage.setItem('po_wtSeen', JSON.stringify(m));
              renderChat();
            }""", NOW)
            page.wait_for_timeout(300)
            m3 = page.evaluate(MEASURE_WT)
            if "marketing:1" not in m3["badges"] or "trial:1" not in m3["badges"]:
                bad(f"{tag}: 탭별 새 글 배지 이상 {m3['badges']}")
            else:
                ok(f"{tag}: 탭별 새 글 배지 {m3['badges']}")
            page.screenshot(path=str(SHOTS / f"v144-wt-badge-{width}-{scheme}.png"), full_page=True)
            page.click("#workTabs .wtb[data-wt='marketing']")
            page.wait_for_timeout(350)
            m4 = page.evaluate(MEASURE_WT)
            if any(b.startswith("marketing:") for b in m4["badges"]):
                bad(f"{tag}: 탭을 열어도 배지가 남음 {m4['badges']}")
            elif m4["bubbles"] != 1:
                bad(f"{tag}: '마케팅·수익화' 탭 글 {m4['bubbles']}건")
            else:
                ok(f"{tag}: 탭을 열면 배지가 사라지고 그 작업장 글 1건")

            # 대회의실에서는 작업장 탭이 보이지 않는다
            page.evaluate("() => { state.room='hall'; state.messages.hall = [ { __key:'-h1', sid:'orvia', name:'오르비아', ts: 1, text:'대회의실 글' } ]; renderChat(); }")
            page.wait_for_timeout(250)
            m5 = page.evaluate(MEASURE_WT)
            if m5["visible"]:
                bad(f"{tag}: 대회의실에서 작업장 탭이 보임")
            else:
                ok(f"{tag}: 대회의실에서는 작업장 탭 숨김")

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

            # ---------- 체험단 자동 보관 ----------
            ctx2 = browser.new_context(viewport={"width": width, "height": 900}, color_scheme=scheme,
                                       has_touch=True, is_mobile=True, device_scale_factor=2,
                                       timezone_id="Asia/Seoul", locale="ko-KR")
            ctx2.add_init_script("window.__DB = {};")
            ctx2.add_init_script(STUB)
            ctx2.route(lambda url: ("gstatic" in url) or ("firebaseio" in url), lambda route: route.abort())
            page2, errors2, cons2 = new_page(ctx2)
            res = page2.evaluate("""(a) => {
              window.__WRITES.length = 0;
              state.trials = a.trials;
              var targets = trAutoTargets().map(t => t.__key);
              trAutoArchive();
              var writes = (window.__WRITES || []).slice();
              /* 스텁 DB 에 반영해 [완료] 탭 화면을 확인한다 */
              writes.forEach(w => {
                var k = String(w.path).split('/').pop();
                if(w.op === 'update' && state.trials[k]){ Object.assign(state.trials[k], w.val); }
              });
              return { targets: targets, writes: writes };
            }""", {"trials": T})
            page2.wait_for_timeout(300)
            targets = sorted(res["targets"])
            if targets != ["a1", "a3", "a4"]:
                bad(f"{tag}: 자동 보관 대상이 {targets} (a1·a3·a4 기대 — a2는 마감+7일 당일, a5는 후보, a6은 발표일 있음)")
            else:
                ok(f"{tag}: 자동 보관 대상 a1(미확인)·a3(미공개)·a4(빈 값)만")
            ups = [w for w in res["writes"] if w["op"] == "update"]
            rems = [w for w in res["writes"] if w["op"] == "remove"]
            if rems:
                bad(f"{tag}: 삭제(remove) 호출 {len(rems)}건 — 보관만 해야 함")
            elif any((u["val"] or {}).get("status") != "완료" or (u["val"] or {}).get("autoArchived") != "v1.44"
                     or not (u["val"] or {}).get("completedAt") for u in ups):
                bad(f"{tag}: 자동 보관 값 이상 {ups[:2]}")
            elif any((u["val"] or {}).get("prevStatus") == "" and (u["val"] or {}).get("prevResult") == "" for u in ups):
                bad(f"{tag}: 옮기기 전 상태(prevStatus/prevResult)가 비었음")
            else:
                ok(f"{tag}: update {len(ups)}건 · status=완료 · autoArchived=v1.44 · completedAt 기록 · 삭제 0건")

            # [완료] 탭 화면 — 보관 카드 + 되돌리기
            page2.evaluate("""() => {
              var keep = state.trials['a1'];
              keep.note = '메모 보존 확인';
              state.trials['a1'] = keep;
              trFilter = 'done';
              setView('trials');
              renderTrials();
            }""")
            page2.wait_for_timeout(350)
            mtr = page2.evaluate(MEASURE_TR)
            titles = [c["title"] for c in mtr["cards"]]
            auto = [c for c in mtr["cards"] if "발표 미확인 보관" in c["tags"]]
            # 자동 보관 update 는 status/prevStatus/prevResult/autoArchived/completedAt/archivedAt 만 건드려야 한다
            keys = set()
            for u in ups:
                keys |= set((u["val"] or {}).keys())
            if len(auto) != 3:
                bad(f"{tag}: [완료] 탭 자동 보관 카드 {len(auto)}장 (3장 기대) {titles}")
            elif keys - {"status", "prevStatus", "prevResult", "autoArchived", "completedAt", "archivedAt", "updatedAt"}:
                bad(f"{tag}: 자동 보관이 다른 값을 덮었음 {sorted(keys)}")
            elif not all(c["revert"] for c in auto):
                bad(f"{tag}: 되돌리기 버튼이 없는 카드 {[c['title'] for c in auto if not c['revert']]}")
            else:
                ok(f"{tag}: [완료] 탭 — 자동 보관 3장 · 신청일/제목/메모 보존 · 되돌리기 버튼")
            if mtr["doc"] > mtr["w"] + 1 or mtr["bad"]:
                bad(f"{tag}: 체험단 화면 가로 넘침 doc={mtr['doc']} w={mtr['w']} {mtr['bad'][:4]}")
            else:
                ok(f"{tag}: 체험단 화면 가로 넘침 없음")
            page2.screenshot(path=str(SHOTS / f"v144-trials-done-{width}-{scheme}.png"), full_page=True)
            if errors2:
                bad(f"{tag}: 체험단 화면 JS 오류 {errors2[:2]}")
            else:
                ok(f"{tag}: 체험단 화면 JS 오류 없음")
            real2 = [c for c in cons2 if not any(k in c for k in
                     ("ERR_FAILED", "ERR_BLOCKED", "net::", "Failed to load resource", "firebase"))]
            if real2:
                bad(f"{tag}: 체험단 화면 콘솔 오류 {real2[:2]}")
            else:
                ok(f"{tag}: 체험단 화면 콘솔 오류 없음")
            ctx2.close()
            print()
        browser.close()

    print()
    if fails:
        print(f"FAILED {len(fails)}")
        for x in fails:
            print(" - " + x)
        return 1
    print("ALL v1.44 checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
