#!/usr/bin/env python3
"""v1.43 점검 — 체험단 종료 묶음·수동 정리 + 로그인 기기 묶음/펼침 + ≤360px 배지 wrap.

로컬 index.html 을 실제 Chromium 으로 열고(firebase·RTDB 스텁) 화면을 그려 잰다.
- 체험단: 발표일이 지난 건은 '종료된 체험단(N)' 묶음으로 접히고 통계는 '보이는 + N' 정합
           · '완료' 탭에는 종료 섹션 없음 · 검색어가 있으면 종료 건도 결과에 포함
           · 자동 삭제 없음(정리 버튼만) · 수정창 select 가 실제 값(후보/신청완료/미신청)을 보존
           · 날짜는 앞부분 일치 파싱 — '2026-12-31 17:00' 은 읽고 '미공개'·빈 값·필드 없음은 종료 아님
- 기기: 최신순 정렬 · (계정·기기·브라우저) 묶음 · [접속내역 N건 ▾] 펼침 유지
        · 차단은 세션별(office/revoked/<uid>) · 펼친 행에서만 별칭·강제 로그아웃
- 320·360·390px 라이트/다크: 가로 넘침 없음 · 토글 독립 줄 · 배지 wrap · JS/콘솔 오류 0

실행:  python3 tests/test_v143_layout.py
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

NOW = 1797448000000          # 2026-12-16 23:46 KST 부근
D = 86400000

ASSISTANTS = {
    "orvia": {"name": "오르비아", "kind": "ai", "role": "총괄 비서", "order": 1, "emoji": "🟣", "room": "hall"},
    "iruvia": {"name": "이루비아", "kind": "ai", "role": "현장 비서", "order": 2, "emoji": "🔵", "room": "hall"},
    "owner": {"name": "대장", "kind": "human", "role": "대장", "order": 5, "emoji": "👑", "room": "hall"},
}

# ---- 로그인 기기 (합성 — 실제 DB 모양 그대로: last/first ms · who/os/br/eh/name/isOwner, ts·blocked 없음) ----
DEVICES = {
    "uA1": {"who": "대장", "os": "Android", "br": "Chrome", "eh": "ehOWNER", "first": NOW - 600 * D // 1, "last": NOW - 1000, "isOwner": True},
    "uA2": {"who": "대장", "os": "Android", "br": "Chrome", "eh": "ehOWNER", "first": NOW - 500 * D // 1, "last": NOW - 3 * D, "isOwner": True},
    "uB1": {"who": "버드", "os": "Linux", "br": "Chrome", "last": NOW - 600000},
    "uB2": {"who": "버드", "os": "Linux", "br": "Chrome", "last": NOW - 1200000},
    "uB3": {"who": "버드", "os": "Linux", "br": "Chrome", "last": NOW - 1800000},
    "uC1": {"who": "오르비아룸", "os": "Windows", "br": "Samsung Internet", "eh": "ehC", "first": NOW - 300 * D // 1, "last": NOW - 7200000, "isOwner": True},
    "uD1": {"who": "조수", "os": "Windows", "br": "Chrome", "last": NOW - 95 * D},
    "uE1": {"who": "옛이름", "os": "Android", "br": "Chrome", "eh": "ehE", "first": NOW - 200 * D // 1, "last": NOW - 2 * D},
    "uE2": {"who": "새이름", "os": "Android", "br": "Chrome", "eh": "ehE", "first": NOW - 100 * D // 1, "last": NOW - 1 * D},
    "uF1": {"who": "태블릿", "os": "Android", "br": "Samsung Internet", "last": NOW - 180 * D},
}
REVOKED = {"uB2": {"ts": NOW - 60000, "by": "대장", "name": "버드"}}

# ---- 체험단 ----
def trial(key, title, status="진행중", result="대기", announce="미확인", **kw):
    t = {"platform": "11번가", "title": title, "status": status, "result": result,
         "announce": announce, "due": "2026-12-20", "applied": "2026-12-01"}
    t.update(kw)
    return key, t

TRIALS = dict([
    trial("k1", "종료-후보-미신청", status="후보", result="미신청", announce="2026-12-05"),
    trial("k2", "종료-신청완료-대기", status="신청완료", result="대기", announce="2026-12-10 16:00"),
    trial("k3", "종료-진행중-대기-시각붙음", announce="2026-12-01 17:00"),
    trial("k4", "오늘발표-보존", announce="2026-12-17"),
    trial("k5", "발표일-미공개", announce="미공개"),
    trial("k6", "발표일-빈값", announce=""),
    trial("k7", "발표일-필드없음"),
    trial("k8", "발표일-주석붙음", announce="2027-01-04(누리집 표기: 1/4)"),
    trial("k9", "완료건", status="완료", result="당첨", announce="2026-12-01"),
    trial("k10", "완료후30일지남", status="완료", result="당첨", announce="2026-11-01",
          completedAt=NOW - 40 * D),
])
del TRIALS["k7"]["announce"]

CARD = {
    "v": 1, "theme": "morning", "title": "12월 17일 아침 브리핑",
    "banner": {"label": "HO그룹 총괄비서실", "emoji": "🌅", "sub": "2026-12-17 목요일 · 양구"},
    "sections": [
        {"type": "weather", "icon": "🌤", "title": "날씨 · 대기질", "badge": "한파주의 · 오후 강풍 예보 있음",
         "now": "-3°", "feels": "체감 -8°", "cond": "맑음", "rain": "강수 10%", "tip": "오후에 바람이 강해져요",
         "pm10": {"value": "42", "grade": "보통"}, "pm25": {"value": "18", "grade": "보통"},
         "days": [{"d": "오늘", "icon": "☀️", "range": "-3/4°", "on": True},
                  {"d": "목", "icon": "🌤", "range": "-2/5°"}]},
        {"type": "mail", "icon": "📧", "title": "메일 · 알림", "badge": "새 4",
         "rows": [{"tag": "보안", "tone": "sec", "text": "새 기기에서 로그인했습니다", "time": "03:12"}]},
    ],
}
CARD_TEXT = "<!--PO_BRIEFING_V1-->" + json.dumps(CARD, ensure_ascii=False) + "<!--/PO_BRIEFING_V1-->"
MESSAGES = [{"__key": "-Kcard", "sid": "iruvia", "name": "이루비아", "emoji": "🔵", "ts": NOW, "text": CARD_TEXT}]

STUB = r"""
(function(){
  window.__WRITES = [];
  var DB = window.__DB || {};
  function get(path){
    var cur = DB;
    var parts = String(path).split('/');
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
  /* 스텁의 onAuthStateChanged(null) 이 1.5초 뒤 noUserBrowse() 로 isOwner 를 되돌리지 않게 고정 */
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
  state.room = 'hall';
  poDeviceId = function(){ return a.uid; };
}
"""

RENDER_TRIALS = """(a) => {
  state.trials = a.trials;
  state.messages = { hall: a.messages };
  setView('trials');
  renderTrials();
}
"""

MEASURE_TRIALS = r"""() => {
  const q = s => document.querySelector(s);
  const out = { w: window.innerWidth, doc: document.documentElement.scrollWidth };
  const stat = q('#trCAll'), on = q('#trCOn');
  out.statAll = stat ? stat.textContent : null;
  out.statAllTitle = stat ? stat.getAttribute('title') : null;
  out.statOn = on ? on.textContent : null;
  out.cards = document.querySelectorAll('#trList > .trcard').length;
  out.titles = [].map.call(document.querySelectorAll('#trList > .trcard .trtitle'), e => e.textContent.trim());
  const tg = q('.trended-h');
  out.toggle = tg ? tg.textContent.trim() : null;
  out.endedShown = !!q('.trended .trcard');
  out.cleanup = q('.trclean-b') ? q('.trclean-b').textContent.trim() : null;
  out.bad = [];
  document.querySelectorAll('#view-trials *').forEach(el => {
    const r = el.getBoundingClientRect();
    if(!r.width && !r.height) return;
    if(r.right > window.innerWidth + 1 || r.left < -1) out.bad.push((el.className || el.tagName) + '@' + Math.round(r.right));
  });
  return out;
}
"""

RENDER_SETTINGS = """(a) => {
  state.isOwner = true;
  setView('settings');
  renderSettings();
}
"""

MEASURE_DEVICES = r"""() => {
  const q = s => document.querySelector(s);
  const out = { w: window.innerWidth, doc: document.documentElement.scrollWidth };
  const cards = [].map.call(document.querySelectorAll('#settingsList .setdev'), c => {
    const n = c.querySelector('.sd-nm'), m = c.querySelector('.sd-m'), tg = c.querySelector('.sd-more');
    return {
      name: n ? n.textContent.trim() : null,
      meta: m ? m.textContent.trim() : null,
      toggle: tg ? tg.textContent.trim() : null,
      expanded: !!c.querySelector('.sd-srow'),
      btns: [].map.call(c.querySelectorAll('.sd-acts button'), b => b.textContent.trim()),
      toggleTop: tg ? Math.round(tg.getBoundingClientRect().top) : null,
      nameBottom: n ? Math.round(n.getBoundingClientRect().bottom) : null,
      toggleFull: tg ? Math.round(tg.getBoundingClientRect().width) >= Math.round(c.getBoundingClientRect().width) - 40 : null
    };
  });
  out.cards = cards;
  out.note = [].map.call(document.querySelectorAll('#settingsList .setnote'), e => e.textContent.trim());
  out.rows = [].map.call(document.querySelectorAll('#settingsList .sd-srow'), r => ({
    recent: (r.querySelector('.sd-sl') || {}).textContent || '',
    tags: [].map.call(r.querySelectorAll('.sd-st span'), s => s.textContent.trim()),
    btns: [].map.call(r.querySelectorAll('.sd-acts button'), b => ({ t: b.textContent.trim(), dis: b.disabled })),
    grid: getComputedStyle(r).display
  }));
  out.bad = [];
  document.querySelectorAll('#settingsList *').forEach(el => {
    const r = el.getBoundingClientRect();
    if(!r.width && !r.height) return;
    if(r.right > window.innerWidth + 1 || r.left < -1) out.bad.push((el.className || el.tagName) + '@' + Math.round(r.right));
  });
  return out;
}
"""

MEASURE_BADGE = r"""() => {
  const sh = document.querySelector('.po-card .po-sh');
  const b = document.querySelector('.po-card .po-badge');
  const t = document.querySelector('.po-card .po-st') || document.querySelector('.po-card .po-si');
  if(!sh || !b) return null;
  const br = b.getBoundingClientRect(), tr = t ? t.getBoundingClientRect() : null;
  return {
    maxW: getComputedStyle(b).maxWidth,
    wrap: getComputedStyle(sh).flexWrap,
    bw: Math.round(br.width), bh: Math.round(br.height),
    bscroll: b.scrollWidth, bclient: b.clientWidth,
    clip: b.scrollWidth > b.clientWidth + 1,
    line: tr ? Math.round(br.top) : null, titleBottom: tr ? Math.round(tr.bottom) : null,
    text: b.textContent.trim()
  };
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
                              (390, "light"), (390, "dark"), (500, "light")):
            tag = f"{width}px·{scheme}"
            ctx = browser.new_context(viewport={"width": width, "height": 820}, color_scheme=scheme,
                                      has_touch=True, is_mobile=True, device_scale_factor=2,
                                      timezone_id="Asia/Seoul", locale="ko-KR")
            ctx.add_init_script("window.__DB = " + json.dumps({"office": {"devices": DEVICES, "revoked": REVOKED}}) + ";")
            ctx.add_init_script(STUB)
            ctx.route(lambda url: ("gstatic" in url) or ("firebaseio" in url), lambda route: route.abort())
            page, errors, cons = new_page(ctx)

            # ---------- 체험단 ----------
            page.evaluate(RENDER_TRIALS, {"trials": TRIALS, "messages": MESSAGES})
            page.wait_for_timeout(350)
            m = page.evaluate(MEASURE_TRIALS)
            print(f"[{tag}] 체험단 statAll={m['statAll']} statOn={m['statOn']} cards={m['cards']} "
                  f"toggle={m['toggle']} cleanup={m['cleanup']}")
            if m["statAll"] != "7+3":
                bad(f"{tag}: 전체 통계가 '보이는 7 + 종료 3' 이 아님 → {m['statAll']} ({m['statAllTitle']})")
            elif "전체 10건" not in (m["statAllTitle"] or ""):
                bad(f"{tag}: 전체 통계 설명(title) 없음 → {m['statAllTitle']}")
            else:
                ok(f"{tag}: 통계 정합 '전체 {m['statAll']}' (title={m['statAllTitle']})")
            if m["statOn"] != "5+3":
                bad(f"{tag}: 진행중 통계가 '보이는 5 + 종료 3' 이 아님 → {m['statOn']}")
            else:
                ok(f"{tag}: 진행중 {m['statOn']} — 숨김 3건 함께 표기")
            if m["cards"] != 7:
                bad(f"{tag}: 기본 목록 카드 {m['cards']}장 (7장 기대: 전체 10 - 종료 3)")
            else:
                ok(f"{tag}: 기본 목록 7장 — 종료 3건은 접힘")
            if any(("종료-" in t) for t in m["titles"]):
                bad(f"{tag}: 종료 건이 기본 목록에 남아 있음 {m['titles']}")
            else:
                ok(f"{tag}: 종료 건이 기본 목록에 없음")
            if "발표일-미공개" not in "".join(m["titles"]) or "오늘발표-보존" not in "".join(m["titles"]):
                bad(f"{tag}: '미공개'·발표일 당일 건이 종료로 오판됨 {m['titles']}")
            else:
                ok(f"{tag}: '미공개'·빈 값·필드없음·발표일 당일 건은 종료 아님")
            if not m["toggle"] or "종료된 체험단 3건" not in m["toggle"]:
                bad(f"{tag}: 종료 묶음 토글 문구 이상 → {m['toggle']}")
            elif m["endedShown"]:
                bad(f"{tag}: 처음부터 종료 카드가 펼쳐져 있음")
            else:
                ok(f"{tag}: '{m['toggle']}' 접힘 상태")
            if not m["cleanup"] or "종료 항목 정리 (1 + 1)" not in m["cleanup"]:
                bad(f"{tag}: 수동 정리 버튼(후보 1 + 완료30일 1) 이상 → {m['cleanup']}")
            else:
                ok(f"{tag}: 수동 정리 버튼 '{m['cleanup']}'")
            if m["doc"] > m["w"] + 1 or m["bad"]:
                bad(f"{tag}: 체험단 화면 가로 넘침 doc={m['doc']} w={m['w']} {m['bad'][:4]}")
            else:
                ok(f"{tag}: 체험단 화면 가로 넘침 없음")
            page.screenshot(path=str(SHOTS / f"v143-trials-{width}-{scheme}.png"), full_page=True)

            # 펼침 → 펼친 상태에서 탭/검색을 오가도 유지되는지(모듈 변수)
            page.click(".trended-h")
            page.wait_for_timeout(220)
            m2 = page.evaluate(MEASURE_TRIALS)
            if not m2["endedShown"] or m2["cards"] != 7:
                bad(f"{tag}: 토글을 눌러도 종료 카드가 펼쳐지지 않음 {m2['endedShown']} cards={m2['cards']}")
            else:
                ok(f"{tag}: 토글 → 종료 카드 펼침(기본 목록 7장 유지)")
            page.click("#trFilterTabs button[data-f='on']")
            page.wait_for_timeout(200)
            page.click("#trFilterTabs button[data-f='all']")
            page.wait_for_timeout(200)
            m3 = page.evaluate(MEASURE_TRIALS)
            if not m3["endedShown"]:
                bad(f"{tag}: 탭을 오간 뒤 종료 묶음 펼침 상태가 초기화됨")
            else:
                ok(f"{tag}: 탭을 오가도 펼침 상태 유지(trShowEnded)")
            page.screenshot(path=str(SHOTS / f"v143-trials-ended-{width}-{scheme}.png"), full_page=True)

            # '완료' 탭 → 종료 섹션 없음
            page.click("#trFilterTabs button[data-f='done']")
            page.wait_for_timeout(200)
            m4 = page.evaluate(MEASURE_TRIALS)
            if m4["toggle"] or m4["endedShown"]:
                bad(f"{tag}: '완료' 탭에 종료 섹션이 남아 있음 {m4['toggle']}")
            elif "+" in (m4["statAll"] or ""):
                bad(f"{tag}: '완료' 탭에서는 숨김이 없는데 +N 표시가 남음 {m4['statAll']}")
            elif m4["cards"] != 2:
                bad(f"{tag}: '완료' 탭 카드 {m4['cards']}장 (2장 기대)")
            else:
                ok(f"{tag}: '완료' 탭 — 종료 섹션 없음 · 통계 {m4['statAll']} · 카드 2장")

            # 검색어가 있으면 종료 건도 결과에 포함
            page.click("#trFilterTabs button[data-f='all']")
            page.fill("#trSearch", "종료-후보")
            page.wait_for_timeout(320)
            m5 = page.evaluate(MEASURE_TRIALS)
            if not any("종료-후보" in t for t in m5["titles"]):
                bad(f"{tag}: 검색 시 종료 건이 결과에 없음 {m5['titles']}")
            elif m5["toggle"]:
                bad(f"{tag}: 검색 중인데 종료 묶음이 남아 있음 {m5['toggle']}")
            elif "+" in (m5["statAll"] or ""):
                bad(f"{tag}: 검색 중인데 통계에 숨김 표시가 남음 {m5['statAll']}")
            else:
                ok(f"{tag}: 검색하면 종료 건도 결과에 포함 (통계 {m5['statAll']})")
            page.fill("#trSearch", "")
            page.wait_for_timeout(320)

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

            # ---------- 로그인 기기 ----------
            ctx2 = browser.new_context(viewport={"width": width, "height": 900}, color_scheme=scheme,
                                       has_touch=True, is_mobile=True, device_scale_factor=2,
                                       timezone_id="Asia/Seoul", locale="ko-KR")
            ctx2.add_init_script("window.__DB = " + json.dumps({"office": {"devices": DEVICES, "revoked": REVOKED}}) + ";")
            ctx2.add_init_script(STUB)
            ctx2.route(lambda url: ("gstatic" in url) or ("firebaseio" in url), lambda route: route.abort())
            page2, errors2, cons2 = new_page(ctx2)
            page2.evaluate(RENDER_SETTINGS)
            page2.wait_for_timeout(700)
            d = page2.evaluate(MEASURE_DEVICES)
            print(f"[{tag}] 기기 cards={[(c['name'], c['meta']) for c in d['cards']]}")
            names = [c["name"] for c in d["cards"]]
            if names != ["대장", "버드", "오르비아룸", "새이름"]:
                bad(f"{tag}: 기기 묶음·최신순 정렬 이상 {names}")
            else:
                ok(f"{tag}: 10세션 → 4묶음, 최신순(대장·버드·오르비아룸·새이름) — 닉네임만 바뀐 세션(eh 공유)은 최근 이름으로 합쳐짐")
            top = d["cards"][0]
            if "세션 2" not in (top["meta"] or "") or "이 기기 포함" not in (top["meta"] or ""):
                bad(f"{tag}: 대표 카드 요약 이상 {top['meta']}")
            elif top["btns"]:
                bad(f"{tag}: 접힌 대표 카드에 세션 버튼이 있음 {top['btns']}")
            else:
                ok(f"{tag}: 대표 카드 '{top['meta']}' — 버튼 없음(요약만)")
            bird = d["cards"][1]
            if "세션 3" not in (bird["meta"] or "") or "차단 1" not in (bird["meta"] or ""):
                bad(f"{tag}: 혼합 상태 요약 이상 {bird['meta']}")
            else:
                ok(f"{tag}: 혼합 묶음 요약 '{bird['meta']}'")
            if not any("90일 넘게 접속하지 않은 기기 묶음 2개(세션 2건)" in n for n in d["note"]):
                bad(f"{tag}: 90일 숨김 안내(묶음 기준) 없음 {d['note']}")
            else:
                ok(f"{tag}: 90일 숨김 안내 — 묶음 2개(세션 2건) · 180일 정리 대상은 그중 1묶음")
            if top["toggleTop"] is None or top["nameBottom"] is None or top["toggleTop"] < top["nameBottom"] - 1:
                bad(f"{tag}: [접속내역] 토글이 독립 줄이 아님 toggleTop={top['toggleTop']} nameBottom={top['nameBottom']}")
            elif not top["toggleFull"]:
                bad(f"{tag}: [접속내역] 토글이 카드 폭을 다 쓰지 않음")
            else:
                ok(f"{tag}: [접속내역] 토글이 카드 폭 독립 줄")
            if d["doc"] > d["w"] + 1 or d["bad"]:
                bad(f"{tag}: 기기 화면 가로 넘침 doc={d['doc']} w={d['w']} {d['bad'][:4]}")
            else:
                ok(f"{tag}: 기기 화면 가로 넘침 없음")
            page2.screenshot(path=str(SHOTS / f"v143-devices-{width}-{scheme}.png"), full_page=True)

            # 펼침 — 세션 행(차단 여부·이 기기 잠금·버튼)
            page2.click("#settingsList .setdev:nth-of-type(2) .sd-more")
            page2.wait_for_timeout(250)
            d2 = page2.evaluate(MEASURE_DEVICES)
            page2.screenshot(path=str(SHOTS / f"v143-devices-open-{width}-{scheme}.png"), full_page=True)
            rows = d2["rows"]
            if len(rows) != 3:
                bad(f"{tag}: 버드 묶음 펼침 세션 행 {len(rows)}개 (3개 기대)")
            else:
                tags = [r["tags"] for r in rows]
                if not any("차단됨" in t for t in tags) or not any("활성" in t for t in tags):
                    bad(f"{tag}: 세션별 차단/활성 판정 이상 {tags}")
                elif any(r["grid"] != "grid" for r in rows):
                    bad(f"{tag}: 세션 행이 grid 가 아님 {[r['grid'] for r in rows]}")
                elif not all(any(b["t"] == "강제 로그아웃" for b in r["btns"]) for r in rows if "차단됨" not in r["tags"]):
                    bad(f"{tag}: 활성 세션에 강제 로그아웃 버튼 없음 {[r['btns'] for r in rows]}")
                elif not all(any(b["t"] == "차단 해제" for b in r["btns"]) for r in rows if "차단됨" in r["tags"]):
                    bad(f"{tag}: 차단 세션에 차단 해제 버튼 없음")
                else:
                    ok(f"{tag}: 펼친 세션 3행 — 차단/활성 세션별 판정 · 별칭·강제 로그아웃 버튼")
            if not all(("최초 " in (r["recent"] or "")) for r in rows):
                bad(f"{tag}: 최초 접속 표기 없음 {[r['recent'] for r in rows]}")
            else:
                ok(f"{tag}: 최초 접속 표기(없으면 최근/기록 없음 대체)")
            # 펼침 유지 — 새로고침(load) 후에도
            page2.evaluate("() => { var b = [].slice.call(document.querySelectorAll('.sd-tools button')); b[b.length-1].click(); }")
            page2.wait_for_timeout(500)
            d3 = page2.evaluate(MEASURE_DEVICES)
            if len(d3["rows"]) != 3:
                bad(f'{tag}: 새로고침(load) 뒤 펼침이 접힘 rows={len(d3["rows"])}')
            else:
                ok(f"{tag}: load() 뒤에도 펼침 유지(_poDevOpen)")
            # 이 기기 세션은 잠금
            lock = [b for r in d3["rows"] for b in r["btns"] if b["t"] == "잠금"]
            page2.click("#settingsList .setdev:nth-of-type(1) .sd-more")
            page2.wait_for_timeout(250)
            d4 = page2.evaluate(MEASURE_DEVICES)
            cur_rows = [r for r in d4["rows"] if "이 기기" in r["tags"]]
            if not cur_rows or not any(b["t"] == "잠금" and b["dis"] for b in cur_rows[0]["btns"]):
                bad(f"{tag}: 이 기기 세션 잠금 버튼이 없음 {cur_rows[:1]}")
            else:
                ok(f"{tag}: 이 기기 세션은 '잠금'(disabled) — 강제 로그아웃 불가")
            page2.screenshot(path=str(SHOTS / f"v143-devices-both-{width}-{scheme}.png"), full_page=True)
            if errors2:
                bad(f"{tag}: 기기 화면 JS 오류 {errors2[:2]}")
            else:
                ok(f"{tag}: 기기 화면 JS 오류 없음")
            real2 = [c for c in cons2 if not any(k in c for k in
                     ("ERR_FAILED", "ERR_BLOCKED", "net::", "Failed to load resource", "firebase"))]
            if real2:
                bad(f"{tag}: 기기 화면 콘솔 오류 {real2[:2]}")
            else:
                ok(f"{tag}: 기기 화면 콘솔 오류 없음")

            # ---------- 배지 wrap (≤360) ----------
            page2.evaluate(RENDER_TRIALS, {"trials": TRIALS, "messages": MESSAGES})
            page2.evaluate("() => { state.messages = { hall: %s }; state.room='hall'; setView('chat'); renderChat(); }" % json.dumps(MESSAGES))
            page2.wait_for_timeout(400)
            bm = page2.evaluate(MEASURE_BADGE)
            if not bm:
                bad(f"{tag}: 배지 측정 실패(브리핑 카드 없음)")
            else:
                print(f"[{tag}] badge={bm}")
                if width <= 480:
                    if bm["maxW"] != "100%" or bm["wrap"] != "wrap":
                        bad(f"{tag}: ≤480px 배지 규칙 미적용 maxWidth={bm['maxW']} wrap={bm['wrap']}")
                    elif bm["clip"]:
                        bad(f"{tag}: 배지 글자가 말줄임으로 잘림 scroll={bm['bscroll']} client={bm['bclient']}")
                    elif bm["bw"] < 40:
                        bad(f"{tag}: 배지 폭이 너무 좁아짐 {bm['bw']}px")
                    else:
                        ok(f"{tag}: 배지 max-width 100% · 말줄임 없음 (폭 {bm['bw']}px, 글자 {bm['bscroll']}px)")
                else:
                    if bm["maxW"] != "48%":
                        bad(f"{tag}: 500px 이상에서는 기존 배지 폭(48%) 유지여야 함 → {bm['maxW']}")
                    else:
                        ok(f"{tag}: 500px 배지 폭 {bm['maxW']} 유지")
            page2.screenshot(path=str(SHOTS / f"v143-badge-{width}-{scheme}.png"), full_page=True)
            ctx2.close()
            print()
        browser.close()

    print()
    if fails:
        print(f"FAILED {len(fails)}")
        for x in fails:
            print(" - " + x)
        return 1
    print("ALL v1.43 layout checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
