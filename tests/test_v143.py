#!/usr/bin/env python3
"""v1.43 기능 점검 — 체험단 종료 판정·값 보존·수동 정리, 기기 강제 로그아웃 안내.

- trParse/trEnded: 앞부분 일치 날짜만 읽고, '미확인'·''·필드 없음·'미공개'는 종료 아님, 발표일 당일도 아님
- 수정창 select 가 실제 값(후보·신청완료 / 미신청)을 그대로 보여 주고, 저장해도 덮어쓰지 않음
- 날짜 칸을 손대지 않으면 원문('2026-12-01 17:00')을 그대로 보존
- 종료 항목 정리: askConfirm 문구(후보·미신청 N건 / 신청·대기 보존 / 완료 30일) → 승인 시 후보+완료30일만 삭제
- 기기: 강제 로그아웃 확인 문구에 approvedEmails 동시 정리 안내 1줄

실행:  python3 tests/test_v143.py
"""
import json
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "index.html").resolve()

LIB = "/workspace/tmp/syslibs2/root/usr/lib/x86_64-linux-gnu:/workspace/tmp/syslibs/root/usr/lib/x86_64-linux-gnu"
EXE = "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome"

NOW = 1797448000000
D = 86400000

TRIALS = {
    "k1": {"platform": "11번가", "title": "종료-후보", "status": "후보", "result": "미신청",
           "announce": "2026-12-05", "due": "2026-12-20", "applied": "2026-12-01"},
    "k2": {"platform": "11번가", "title": "종료-신청완료", "status": "신청완료", "result": "대기",
           "announce": "2026-12-10 16:00", "due": "2026-12-20", "applied": "2026-12-01"},
    "k3": {"platform": "11번가", "title": "종료-진행중-시각", "status": "진행중", "result": "대기",
           "announce": "2026-12-01 17:00", "due": "2026-12-20", "applied": "2026-12-01"},
    "k4": {"platform": "11번가", "title": "발표일-당일", "status": "진행중", "result": "대기",
           "announce": "2026-12-17", "due": "2026-12-20", "applied": "2026-12-01"},
    "k5": {"platform": "11번가", "title": "발표일-미공개", "status": "진행중", "result": "대기",
           "announce": "미공개", "due": "2026-12-20", "applied": "2026-12-01"},
    "k6": {"platform": "11번가", "title": "발표일-빈값", "status": "진행중", "result": "대기",
           "announce": "", "due": "2026-12-20", "applied": "2026-12-01"},
    "k7": {"platform": "11번가", "title": "발표일-없음", "status": "진행중", "result": "대기",
           "due": "2026-12-20", "applied": "2026-12-01"},
    "k8": {"platform": "11번가", "title": "완료-30일지남", "status": "완료", "result": "당첨",
           "announce": "2026-11-01", "due": "2026-11-10", "applied": "2026-11-01", "completedAt": NOW - 40 * D},
}

DEVICES = {
    "uX1": {"who": "대장", "os": "Android", "br": "Chrome", "eh": "ehX", "first": NOW - 30 * D, "last": NOW - 1000, "isOwner": True},
    "uX2": {"who": "버드", "os": "Linux", "br": "Chrome", "last": NOW - 600000},
}
REVOKED = {}

STUB = open(str(ROOT / "tests" / "_stub_v143.js"), encoding="utf-8").read() if (ROOT / "tests" / "_stub_v143.js").exists() else None

STUB = r"""
(function(){
  window.__WRITES = [];
  var DB = window.__DB || {};
  function get(path){
    var cur = DB, parts = String(path).split('/');
    for(var i = 0; i < parts.length; i++){ if(cur == null) return null; cur = cur[parts[i]]; }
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
      limitToLast: function(){ return r; }, orderByKey: function(){ return r; }, orderByChild: function(){ return r; },
      endAt: function(){ return r; }, startAt: function(){ return r; }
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
  var st = document.createElement('style');
  st.textContent = '#browse,#poSplash,#entry{display:none!important}';
  document.head.appendChild(st);
}
"""

SETUP = """(a) => {
  state.isOwner = true; state.isApproved = true;
  state.selfProfile = { name: '대장' }; state.sender = 'me'; state.room = 'hall';
  state.trials = a.trials;
  poDeviceId = function(){ return 'uX1'; };
  setView('trials');
  renderTrials();
}
"""


def main() -> int:
    env = dict(os.environ)
    env["LD_LIBRARY_PATH"] = LIB
    fails = []

    def bad(m):
        fails.append(m); print("FAIL " + m)

    def ok(m):
        print("PASS " + m)

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=EXE, args=["--no-sandbox"], env=env)
        ctx = browser.new_context(viewport={"width": 390, "height": 900}, timezone_id="Asia/Seoul", locale="ko-KR")
        ctx.add_init_script("window.__DB = " + json.dumps({"office": {"devices": DEVICES, "revoked": REVOKED, "trials": TRIALS}}) + ";")
        ctx.add_init_script(STUB)
        ctx.route(lambda url: ("gstatic" in url) or ("firebaseio" in url), lambda route: route.abort())
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(HTML.as_uri())
        page.wait_for_timeout(800)
        page.evaluate(HIDE)
        page.wait_for_timeout(500)
        page.evaluate(HIDE)
        page.evaluate(SETUP, {"trials": TRIALS})
        page.wait_for_timeout(300)

        # 1) 종료 판정
        r = page.evaluate("""() => {
          const k = kk => { const t = state.trials[kk]; t.__key = kk; return trEnded(t); };
          return { k1: k('k1'), k2: k('k2'), k3: k('k3'), k4: k('k4'), k5: k('k5'),
                   k6: k('k6'), k7: k('k7'), k8: k('k8'),
                   p1: trDate10('2026-12-31 17:00'), p2: trDate10('2027-01-04(누리집 표기: 1/4)'),
                   p3: String(trParse('11/30')), p4: String(trParse('')), p5: String(trParse('미확인')),
                   p6: (function(){ var d = trParse('2026-12-31 17:00'); return d ? (d.getFullYear()+'-'+(d.getMonth()+1)+'-'+d.getDate()) : ''; })() };
        }""")
        if not (r["k1"] and r["k2"] and r["k3"]) or r["k4"] or r["k5"] or r["k6"] or r["k7"] or r["k8"]:
            bad(f"종료 판정 이상 {r}")
        else:
            ok("종료 판정 — '2026-12-05'·'2026-12-10 16:00'·'2026-12-01 17:00' 만 종료 · 당일·미공개·빈값·필드없음·완료건은 아님")
        if r["p1"] != "2026-12-31" or r["p2"] != "2027-01-04" or r["p6"] != "2026-12-31" or r["p3"] != "null" or r["p4"] != "null" or r["p5"] != "null":
            bad(f"trParse 앞부분 일치 이상 {r}")
        else:
            ok("trParse — 시각·주석이 붙은 날짜만 앞 10자로 읽고, '11/30'·''·'미확인'은 null(종료 아님)")

        # 2) 수정창 — 실제 값 보존
        page.evaluate("() => openTrialsModal('k1')")
        page.wait_for_timeout(200)
        v = page.evaluate("""() => ({ st: $('#trFStatus').value, rs: $('#trFResult').value,
                                       ann: $('#trFAnnounce').value, due: $('#trFDue').value })""")
        if v["st"] != "후보" or v["rs"] != "미신청":
            bad(f"수정창 select 가 실제 값을 못 보여 줌 {v}")
        else:
            ok(f"수정창 — 상태 '{v['st']}' · 결과 '{v['rs']}' 그대로 표시")
        page.click("#trSave")
        page.wait_for_timeout(250)
        w = page.evaluate("() => window.__WRITES.filter(x => x.path.indexOf('office/trials/') === 0)")
        payload = w[-1]["val"] if w else {}
        if payload.get("status") != "후보" or payload.get("result") != "미신청" or payload.get("announce") != "2026-12-05":
            bad(f"저장 시 값이 덮임 {payload}")
        else:
            ok("저장해도 후보·미신청·발표일 그대로 (조용히 진행중/대기로 바뀌지 않음)")

        # 3) 날짜 원문 보존 ('2026-12-01 17:00')
        page.evaluate("() => openTrialsModal('k3')")
        page.wait_for_timeout(200)
        v3 = page.evaluate("() => ({ ann: $('#trFAnnounce').value })")
        page.click("#trSave")
        page.wait_for_timeout(250)
        w = page.evaluate("() => window.__WRITES.filter(x => x.path.indexOf('office/trials/k3') === 0)")
        p3 = w[-1]["val"] if w else {}
        if v3["ann"] != "2026-12-01" or p3.get("announce") != "2026-12-01 17:00":
            bad(f"날짜 원문 보존 실패 field={v3['ann']} saved={p3.get('announce')}")
        else:
            ok("날짜 칸은 2026-12-01 로 보여 주고, 손대지 않고 저장하면 원문 '2026-12-01 17:00' 유지")

        # 4) 완료로 바꾸면 completedAt
        page.evaluate("() => openTrialsModal('k2')")
        page.wait_for_timeout(150)
        page.select_option("#trFStatus", "완료")
        page.click("#trSave")
        page.wait_for_timeout(250)
        w = page.evaluate("() => window.__WRITES.filter(x => x.path.indexOf('office/trials/k2') === 0)")
        p2 = w[-1]["val"] if w else {}
        if p2.get("status") != "완료" or not p2.get("completedAt"):
            bad(f"완료 전환 시 completedAt 없음 {p2}")
        else:
            ok("상태를 완료로 바꾸면 completedAt 기록(30일 보관 기준)")

        # 5) 수동 정리 — 문구와 삭제 범위
        page.evaluate("() => { state.trials = %s; renderTrials(); }" % json.dumps(TRIALS))
        page.wait_for_timeout(250)
        page.click(".trclean-b")
        page.wait_for_timeout(200)
        ctext = page.text_content("#cmText") or ""
        print("  cmText:", ctext.replace("\n", " | "))
        if "후보·미신청 1건" not in ctext or "신청·대기 2건" not in ctext or "완료 후 30일이 지난 1건" not in ctext:
            bad(f"정리 확인 문구 이상: {ctext!r}")
        else:
            ok("정리 확인 문구 — 후보·미신청 1건 지움 / 신청·대기 2건 보존 / 완료 30일 1건 함께")
        page.evaluate("() => { window.__WRITES = []; }")
        page.click("#cmYes")
        page.wait_for_timeout(300)
        rm = page.evaluate("() => window.__WRITES.filter(x => x.op === 'remove').map(x => x.path).sort()")
        if rm != ["office/trials/k1", "office/trials/k8"]:
            bad(f"삭제 범위 이상 {rm}")
        else:
            ok(f"승인 시 삭제된 항목 {rm} — 신청·대기(k2·k3)는 그대로")

        # 6) 자동 삭제 없음 — 렌더를 여러 번 돌려도 remove 호출 0
        page.evaluate("() => { window.__WRITES = []; for(let i=0;i<5;i++) renderTrials(); }")
        page.wait_for_timeout(300)
        rm2 = page.evaluate("() => window.__WRITES.filter(x => x.op === 'remove').length")
        if rm2:
            bad(f"자동 삭제가 남아 있음 — remove {rm2}회")
        else:
            ok("렌더·스냅숏을 반복해도 자동 삭제 0건 (trPurgeExpired 제거 확인)")

        # 7) 기기 강제 로그아웃 확인 문구 — approvedEmails 안내
        page.evaluate("""() => {
          state.isOwner = true; setView('settings'); renderSettings();
        }""")
        page.wait_for_timeout(700)
        page.click("#settingsList .setdev:nth-of-type(2) .sd-more")
        page.wait_for_timeout(250)
        page.evaluate("""() => {
          const row = [].slice.call(document.querySelectorAll('#settingsList .sd-srow'))
            .filter(r => (r.textContent || '').indexOf('강제 로그아웃') >= 0)[0];
          row.querySelector('.sd-x').click();
        }""")
        page.wait_for_timeout(200)
        ct = page.text_content("#cmText") or ""
        print("  cmText:", ct.replace("\n", " | "))
        if "approvedEmails" not in ct or "같은 이메일" not in ct:
            bad(f"강제 로그아웃 확인 문구에 approvedEmails 안내 없음: {ct!r}")
        else:
            ok("강제 로그아웃 확인 문구에 '같은 이메일 자동 입장도 막힘(approvedEmails 정리)' 1줄 포함")

        if errors:
            bad(f"JS 오류 {errors[:2]}")
        else:
            ok("JS 오류 없음")
        browser.close()

    print()
    if fails:
        print(f"FAILED {len(fails)}")
        for x in fails:
            print(" - " + x)
        return 1
    print("ALL v1.43 functional checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
