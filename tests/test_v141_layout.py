#!/usr/bin/env python3
"""v1.41 레이아웃 점검 — 브리핑 카드 가독성 보완.

로컬 index.html 을 실제 Chromium 으로 열고(firebase·RTDB 스텁) 브리핑 카드를 그려 잰다.
- 글자 크기: 본문 .po-lt 13px · 상세 11.5px · 섹션 제목 13.5px · 항목 제목 14.5px · 금액 15px
             태그·배지·시간·칩·범례·날씨 11px 이상 · 「더보기」 높이 34px 이상
- 320·360·390px: 가로 스크롤 없음 · 두 칸/알약 칸 1단 · 칩 글자 세로 쪼개짐 없음
- 500px: 두 칸이 2단으로 놓이고 각 칸 폭 150px 이상
- 카드 말풍선만 폭 100%, 일반 텍스트 말풍선은 82% 유지
- 중요한 행(tone:sec)은 3줄 · 실제로 잘린 행에만 ▾(po-cut) — 잘린 행에 표시가 빠지면 실패
- ▾ 를 탭하면 그 항목만 펼쳐지고 표시가 사라진다
- 라이트 보조 글자 대비 4.5:1 이상 · 다크도 4.5:1 이상
- 콘솔·페이지 JS 오류 0건

실행:  python3 tests/test_v141_layout.py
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

ASSISTANTS = {
    "orvia": {"name": "오르비아", "kind": "ai", "role": "총괄 비서", "order": 1, "emoji": "🟣", "room": "hall"},
    "iruvia": {"name": "이루비아", "kind": "ai", "role": "현장 비서", "order": 2, "emoji": "🔵", "room": "hall"},
    "elUAokTcojaNObfR0UfWyKHtcdY2": {"name": "대장", "kind": "human", "role": "대장", "order": 5, "emoji": "👑", "room": "hall"},
    "a1796302308787": {"name": "오르비아룸", "kind": "ai", "role": "사원", "order": 6, "emoji": "🟣", "room": "hall"},
}

# 2026-12-16 아침 브리핑과 같은 모양(값은 시험용)
CARD = {
    "v": 1,
    "theme": "morning",
    "title": "12월 16일 아침 브리핑",
    "banner": {"label": "HO그룹 총괄비서실", "emoji": "🌅", "sub": "2026-12-16 수요일 · 양구"},
    "sections": [
        {
            "type": "weather", "icon": "🌤", "title": "날씨 · 대기질", "badge": "한파주의",
            "now": "-3°", "feels": "체감 -8°", "cond": "맑음", "rain": "강수 10%",
            "tip": "오후에 바람이 강해져요",
            "pm10": {"value": "42", "grade": "보통"}, "pm25": {"value": "18", "grade": "보통"},
            "days": [
                {"d": "오늘", "icon": "☀️", "range": "-3/4°", "on": True},
                {"d": "목", "icon": "🌤", "range": "-2/5°"},
                {"d": "금", "icon": "☁️", "range": "0/6°"},
                {"d": "토", "icon": "🌧", "range": "2/7°"},
                {"d": "일", "icon": "🌤", "range": "-1/5°"},
                {"d": "월", "icon": "☀️", "range": "-4/3°"},
                {"d": "화", "icon": "☁️", "range": "-2/4°"},
            ],
        },
        {
            "type": "store", "icon": "🛍", "title": "스토어 · 소싱", "badge": "2건 대기",
            "cells": [
                {"svc": "쿠팡윙", "main": "겨울 퍼 슬리퍼", "amount": "12,900원",
                 "amountNote": "마진 31%",
                 "lines": ["판매 8건 · 반품 1건", "재고 24개 남음", "오늘 14시 출고 마감"]},
                {"svc": "스마트스토어", "main": "자연공유 3종세트", "amount": "24,800원",
                 "lines": ["상세페이지 수정 요청 2건", "리뷰 평점 4.8"]},
            ],
            "chips": [
                {"text": "도매신 주문", "value": "3건"},
                {"text": "발주 확인", "value": "대기 2"},
                {"text": "배송 지연", "value": "1건", "off": True},
            ],
        },
        {
            "type": "schedule", "icon": "📌", "title": "일정 · 기한", "badge": "3건",
            "rows": [
                {"tag": "기한", "tone": "sec", "text": "렉스턴 보험 갱신 서류 제출 — 오늘 18시까지 보험사에 보내야 해요(미제출이면 다음 주 재심사)",
                 "time": "오늘", "sub": "18:00"},
                {"tag": "기한", "tone": "sec", "text": "운전면허 적성검사 예약 확정 문자 확인 필요", "time": "오늘"},
                {"tag": "참고", "tone": "info", "text": "핫딜헌터 무료응모 18:30 루틴", "time": "18:30"},
                {"tag": "참고", "tone": "info", "text": "12월 4주차 경기도 퀴즈 응모", "sub": "마감 12/18"},
            ],
            "note": "메일은 광고를 빼고 기한·결제만 골랐어요.",
            "work": {"label": "업무 비중", "total": "오늘 6건",
                     "items": [{"name": "스토어", "pct": 40, "color": "#8B72D6"},
                               {"name": "일정", "pct": 35, "color": "#2F9E68"},
                               {"name": "조사", "pct": 25, "color": "#E8A33D"}]},
        },
        {
            "type": "mail", "icon": "📧", "title": "메일 · 알림", "badge": "새 4",
            "rows": [
                {"tag": "보안", "tone": "sec", "text": "새 기기에서 로그인했습니다 — 본인이 아니면 지금 바로 비밀번호를 바꾸고 로그인 기기 목록에서 모르는 기기를 지워 주세요", "time": "03:12"},
                {"tag": "결제", "tone": "amber", "text": "구글 저장공간 결제 예정 안내", "time": "12/17"},
                {"tag": "광고", "tone": "info", "text": "Temu 연말 세일", "time": "어제"},
            ],
        },
    ],
}

CARD_TEXT = "<!--PO_BRIEFING_V1-->" + json.dumps(CARD, ensure_ascii=False) + "<!--/PO_BRIEFING_V1-->"

MESSAGES = [
    {"__key": "-Kplain", "sid": "orvia", "name": "오르비아", "emoji": "🟣", "ts": 1797358000000,
     "text": "카드 없이 그냥 글만 있는 말풍선입니다. 이 폭은 v1.41에서도 그대로 82%여야 합니다."},
    {"__key": "-Kcard", "sid": "iruvia", "name": "이루비아", "emoji": "🔵", "ts": 1797359000000,
     "text": CARD_TEXT},
]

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
}
"""

RENDER = """(a) => {
  state.isOwner = a.owner;
  state.isApproved = true;
  state.assistants = a.assistants;
  state.selfProfile = { name: '대장' };
  state.sender = 'me';
  state.room = 'hall';
  state.messages = { hall: a.messages };
  try{ setView('chat'); }catch(e){}
  renderChat();
}
"""

MEASURE = r"""() => {
  const out = {};
  const card = document.querySelector('.po-card');
  const sec = card ? card.parentElement : null;
  out.innerWidth = window.innerWidth;
  out.docScroll = document.documentElement.scrollWidth;
  out.cardFound = !!card;
  if(!card) return out;
  const cs = el => getComputedStyle(el);
  const fs = sel => { const e = card.querySelector(sel); return e ? parseFloat(cs(e).fontSize) : null; };
  out.fonts = {
    card: parseFloat(cs(card).fontSize),
    lt: fs('.po-lt'), cd: fs('.po-cd'), snote: fs('.po-snote'), air: fs('.po-air'),
    bl: fs('.po-bl'), bc: fs('.po-bc'), wsum: fs('.po-wsum span'), svc: fs('.po-svc'),
    st: fs('.po-st'), cb: fs('.po-cb'), amt: fs('.po-amt'), amtSmall: fs('.po-amt small'),
    lm: fs('.po-lm'), tag: fs('.po-tag'), badge: fs('.po-badge'), lg: fs('.po-lg'),
    chip: fs('.po-chip'), dci: fs('.po-dc i'), dcb: fs('.po-dc b'), more: fs('.po-morebtn')
  };
  const mb = card.querySelector('.po-morebtn');
  out.moreH = mb ? Math.round(mb.getBoundingClientRect().height) : null;
  out.lineHeights = { lt: cs(card.querySelector('.po-lt')).lineHeight };

  /* 가로 넘침 */
  out.cardRect = (() => { const r = card.getBoundingClientRect();
    return { l: Math.round(r.left), r: Math.round(r.right), w: Math.round(r.width) }; })();
  const bad = [];
  card.querySelectorAll('*').forEach(el => {
    const r = el.getBoundingClientRect();
    if(!r.width && !r.height) return;
    if(r.right > window.innerWidth + 1 || r.left < -1) bad.push((el.className || el.tagName) + '@' + Math.round(r.right));
  });
  out.bad = bad.slice(0, 8);

  /* 두 칸·알약 칸 배치 */
  const sec0 = card.querySelector('.po-sec');
  out.secInner = sec0 ? Math.round(sec0.clientWidth - parseFloat(cs(sec0).paddingLeft) - parseFloat(cs(sec0).paddingRight)) : null;
  const cells = [].map.call(card.querySelectorAll('.po-two .po-cell'), el => {
    const r = el.getBoundingClientRect();
    return { t: Math.round(r.top), l: Math.round(r.left), w: Math.round(r.width), h: Math.round(r.height) };
  });
  out.cells = cells;
  const mini = card.querySelector('.po-mini');
  out.miniW = mini ? Math.round(mini.getBoundingClientRect().width) : null;
  out.chips = [].map.call(card.querySelectorAll('.po-chip'), el => {
    const r = el.getBoundingClientRect();
    return { w: Math.round(r.width), h: Math.round(r.height), t: Math.round(r.top), l: Math.round(r.left),
             text: (el.textContent || '').trim().slice(0, 20) };
  });
  out.chipRows = new Set(out.chips.map(c => c.t)).size;

  /* 잘린 행 표시 */
  const rows = [].map.call(card.querySelectorAll('.po-lt'), el => ({
    text: (el.textContent || '').trim().slice(0, 20),
    sh: el.scrollHeight, ch: el.clientHeight,
    clamped: el.scrollHeight > el.clientHeight + 1,
    mark: el.classList.contains('po-cut'),
    clamp: cs(el).webkitLineClamp || cs(el).getPropertyValue('-webkit-line-clamp')
  }));
  out.rows = rows;
  out.impClamp = (() => { const r = card.querySelector('.po-lrow.po-imp .po-lt');
    return r ? (cs(r).webkitLineClamp || cs(r).getPropertyValue('-webkit-line-clamp')) : null; })();
  out.impCount = card.querySelectorAll('.po-lrow.po-imp').length;

  /* 말풍선 폭 — 카드는 둘레(아바타·간격)를 빼고 남는 폭을 다 쓴다 */
  const mrows = [].map.call(document.querySelectorAll('#chatBox .msg'), r => {
    const b = r.querySelector('.bubble'), bd = r.querySelector('.bd'), av = r.querySelector('.av');
    if(!b || !bd) return null;
    const rr = r.getBoundingClientRect(), bb = b.getBoundingClientRect();
    const avW = av ? av.getBoundingClientRect().width : 0;
    return { card: b.classList.contains('po-has-card'), rowW: Math.round(rr.width),
             bubW: Math.round(bb.width), bdW: Math.round(bd.getBoundingClientRect().width),
             avW: Math.round(avW), avGap: Math.round(bd.getBoundingClientRect().left - (av ? av.getBoundingClientRect().right : 0)),
             bdMax: cs(bd).maxWidth };
  }).filter(Boolean);
  out.bubs = mrows;

  /* 대비 — 카드 안 보조 글자 */
  function rgb(s){ const m = String(s).match(/[\d.]+/g); if(!m) return null;
    if(m.length > 3 && Number(m[3]) === 0) return null; return m.slice(0,3).map(Number); }
  function lum(c){ return c.map(v => { v/=255; return v<=0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4); })
    .reduce((a,v,i) => a + v*[0.2126,0.7152,0.0722][i], 0); }
  function bgOf(el){ let n = el;
    while(n && n !== document.documentElement){ const b = rgb(cs(n).backgroundColor); if(b) return b; n = n.parentElement; }
    return [255,255,255]; }
  out.contrast = {};
  [['.po-cd','상세'], ['.po-lm','시간'], ['.po-snote','각주'], ['.po-tag.info','태그'], ['.po-tag.sec','보안태그'], ['.po-tag.amber','기한태그'], ['.po-badge','배지'], ['.po-air','대기질'], ['.po-lg','범례']].forEach(([sel, name]) => {
    const e = card.querySelector(sel);
    if(!e) { out.contrast[name] = null; return; }
    const fg = rgb(cs(e).color), bg = bgOf(e);
    const l1 = lum(fg), l2 = lum(bg);
    out.contrast[name] = Math.round(((Math.max(l1,l2)+0.05)/(Math.min(l1,l2)+0.05)) * 100) / 100;
  });
  return out;
}
"""

EXPAND = r"""() => {
  const el = document.querySelector('.po-lt.po-cut, .po-cb.po-cut, .po-bc.po-cut, .po-amt.po-cut');
  if(!el) return null;
  const before = { ch: el.clientHeight, sh: el.scrollHeight, mark: el.classList.contains('po-cut'), sel: el.className };
  el.click();
  return { before: before, after: { ch: el.clientHeight, sh: el.scrollHeight, show: el.classList.contains('po-x'),
           mark: el.classList.contains('po-cut') }, text: (el.textContent || '').slice(0, 20) };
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

    want_fonts = {"card": (13, 13), "lt": (13, 13), "cd": (11.5, 12), "snote": (11, 12), "air": (11, 12),
                  "bl": (11, 12), "bc": (11, 12), "wsum": (11, 12), "svc": (11, 12),
                  "st": (13.5, 14), "cb": (14.5, 15), "amt": (14.5, 15), "amtSmall": (11, 11),
                  "lm": (11, 11), "tag": (11, 11), "badge": (11, 11), "lg": (11, 11),
                  "chip": (11, 11), "dci": (11, 11), "dcb": (11, 11), "more": (12, 12)}

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=EXE, args=["--no-sandbox"], env=env)
        for width, scheme in ((320, "light"), (320, "dark"), (360, "light"), (360, "dark"),
                              (390, "light"), (390, "dark"), (500, "light"), (700, "light")):
            tag = f"{width}px·{scheme}"
            ctx = browser.new_context(viewport={"width": width, "height": 820}, color_scheme=scheme,
                                      has_touch=True, is_mobile=True, device_scale_factor=2)
            ctx.add_init_script(STUB)
            ctx.route(lambda url: ("gstatic" in url) or ("firebaseio" in url), lambda route: route.abort())
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            cons = []
            page.on("console", lambda msg: cons.append(msg.text) if msg.type == "error" else None)
            page.goto(HTML.as_uri())
            page.wait_for_timeout(900)
            page.evaluate(HIDE)
            page.wait_for_timeout(700)
            page.evaluate(HIDE)
            page.evaluate(RENDER, {"owner": True, "assistants": ASSISTANTS, "messages": MESSAGES})
            page.wait_for_timeout(450)

            m = page.evaluate(MEASURE)
            if not m.get("cardFound"):
                bad(f"{tag}: 카드가 그려지지 않음")
                ctx.close()
                continue
            f = m["fonts"]
            print(f"[{tag}] fonts={f} moreH={m['moreH']} cells={[(c['l'], c['w']) for c in m['cells']]} "
                  f"chips={[(c['w'], c['h']) for c in m['chips']]}")

            # 1) 글자 크기
            rolled = []
            for k, (lo, hi) in want_fonts.items():
                v = f.get(k)
                if v is None:
                    rolled.append(f"{k}=없음")
                elif v < lo - 0.01 or v > hi + 0.01:
                    rolled.append(f"{k}={v}px")
            if rolled:
                bad(f"{tag}: 글자 크기 기준 밖 {rolled}")
            else:
                ok(f"{tag}: 글자 크기 기준 충족(본문 {f['lt']}px·상세 {f['cd']}px·제목 {f['st']}px·금액 {f['amt']}px)")
            lh = float(str(m["lineHeights"]["lt"]).replace("px", ""))
            if abs(lh - round(f["lt"] * 1.48, 1)) > 0.6:
                bad(f"{tag}: 본문 행간 {lh}px (13px×1.48≈19.2px 기대)")
            else:
                ok(f"{tag}: 본문 행간 {lh}px (1.48배)")
            if m["moreH"] is None or m["moreH"] < 34:
                bad(f"{tag}: 「더보기」 높이 {m['moreH']}px (34px 이상 기대)")
            else:
                ok(f"{tag}: 「더보기」 높이 {m['moreH']}px — 손가락 탭 34px 이상")

            # 2) 넘침·폭
            if m["docScroll"] > m["innerWidth"] + 1:
                bad(f"{tag}: 페이지 가로 스크롤 {m['docScroll']}>{m['innerWidth']}")
            elif m["bad"]:
                bad(f"{tag}: 화면 밖으로 나간 요소 {m['bad']}")
            else:
                ok(f"{tag}: 가로 넘침·화면 밖 요소 없음 (카드 폭 {m['cardRect']['w']}px)")

            # 3) 두 칸 배치
            cells = m["cells"]
            if len(cells) < 2:
                bad(f"{tag}: 두 칸(.po-cell) {len(cells)}개 — 카드 구조 확인 필요")
            elif width <= 600:
                if len({c["l"] for c in cells}) != 1 or len({c["t"] for c in cells}) != len(cells):
                    bad(f"{tag}: 두 칸이 1단으로 쌓이지 않음 {[(c['l'], c['t']) for c in cells]}")
                elif m["secInner"] and min(c["w"] for c in cells) < m["secInner"] - 2:
                    bad(f"{tag}: 1단 칸 폭 {[c['w'] for c in cells]} 이 섹션 안쪽({m['secInner']}px)을 다 못 씀")
                else:
                    ok(f"{tag}: 두 칸 1단 스택 (폭 {[c['w'] for c in cells]} / 섹션 안쪽 {m['secInner']}px)")
            else:
                same_row = [c for c in cells if c["t"] == cells[0]["t"]]
                if len(same_row) != 2 or min(c["w"] for c in cells) < 150:
                    bad(f"{tag}: 넓은 화면에서 두 칸 2단이 아님 {[(c['t'], c['w']) for c in cells]}")
                else:
                    ok(f"{tag}: 두 칸 2단 (폭 {[c['w'] for c in cells]})")

            # 4) 알약 칸 — 320/360/390은 한 줄에 하나, 글자 세로 쪼개짐 없음
            chips = m["chips"]
            if not chips:
                bad(f"{tag}: 알약 칸(.po-chip) 없음")
            else:
                if width <= 480:
                    if m["chipRows"] != len(chips):
                        bad(f"{tag}: 알약 칸이 한 줄에 하나가 아님 (줄 {m['chipRows']} / 칸 {len(chips)})")
                    elif min(c["w"] for c in chips) < (m["miniW"] or 0) * 0.95:
                        bad(f"{tag}: 알약 칸 폭 {[c['w'] for c in chips]} (미니 영역 {m['miniW']}px)")
                    else:
                        ok(f"{tag}: 알약 칸 {len(chips)}개가 한 줄에 하나 (폭 {chips[0]['w']}px)")
                tall = [c for c in chips if c["h"] > 46]
                if tall:
                    bad(f"{tag}: 알약 칸이 세로로 쪼개짐(높이 {[c['h'] for c in tall]}px) {[c['text'] for c in tall]}")
                else:
                    ok(f"{tag}: 알약 칸 높이 {[c['h'] for c in chips]}px — 세로 쪼개짐 없음")

            # 5) 잘린 행 표시
            clamped = [r for r in m["rows"] if r["clamped"]]
            unmarked = [r for r in clamped if not r["mark"]]
            if unmarked:
                bad(f"{tag}: 잘렸는데 ▾ 표시가 없는 행 {[r['text'] for r in unmarked]}")
            else:
                ok(f"{tag}: 잘린 행 {len(clamped)}개 모두 ▾ 표시 (전체 행 {len(m['rows'])}개)")
            if m["impCount"] < 1:
                bad(f"{tag}: 중요한 행(.po-imp)이 없음 — tone:sec 행 확인")
            elif str(m["impClamp"]) not in ("3", "3.0"):
                bad(f"{tag}: 중요한 행 줄 수 {m['impClamp']} (3줄 기대)")
            else:
                ok(f"{tag}: 중요한 행 {m['impCount']}개는 3줄까지")

            # 6) 말풍선 폭 — 카드는 남는 폭을 다 쓰고, 일반 글은 82%
            bubs = m["bubs"]
            card_b = [b for b in bubs if b["card"]]
            plain_b = [b for b in bubs if not b["card"]]
            if not card_b or not plain_b:
                bad(f"{tag}: 말풍선 측정 실패 {bubs}")
            else:
                cb, pb = card_b[0], plain_b[0]
                avail = cb["rowW"] - cb["avW"] - cb["avGap"]
                if cb["bdMax"] != "100%" or pb["bdMax"] != "82%":
                    bad(f"{tag}: 말풍선 폭 규칙 카드={cb['bdMax']} 일반={pb['bdMax']}")
                elif cb["bubW"] < avail - 2:
                    bad(f"{tag}: 카드 말풍선 {cb['bubW']}px — 쓸 수 있는 폭 {avail}px 을 다 못 씀")
                elif cb["bubW"] <= pb["bubW"]:
                    bad(f"{tag}: 카드 말풍선({cb['bubW']}px)이 일반({pb['bubW']}px)보다 넓지 않음")
                else:
                    ok(f"{tag}: 카드 말풍선 {cb['bubW']}px (쓸 수 있는 폭 {avail}px) / 일반 {pb['bubW']}px — 카드만 100%")

            # 7) 대비
            low = {k: v for k, v in m["contrast"].items() if v is not None and v < 4.5}
            none = [k for k, v in m["contrast"].items() if v is None]
            if low:
                bad(f"{tag}: 보조 글자 대비 미달 {low}")
            elif none:
                bad(f"{tag}: 대비를 재지 못한 요소 {none}")
            else:
                ok(f"{tag}: 보조 글자 대비 {m['contrast']} — 모두 4.5:1 이상")

            page.screenshot(path=str(SHOTS / f"v141-card-{width}-{scheme}.png"), full_page=True)

            # 8) ▾ 탭 → 펼침
            ex = page.evaluate(EXPAND)
            if not ex:
                if clamped:
                    bad(f"{tag}: 잘린 행은 있는데 ▾ 탭 시험을 못 함")
                else:
                    ok(f"{tag}: 잘린 행이 없어 ▾ 표시·펼침 시험은 생략(320px에서 확인)")
            elif not ex["after"]["show"]:
                bad(f"{tag}: 탭해도 펼쳐지지 않음 {ex}")
            elif ex["after"]["mark"]:
                bad(f"{tag}: 펼친 뒤에도 ▾ 표시가 남음 {ex}")
            else:
                ok(f"{tag}: 잘린 행을 탭하면 펼쳐짐 ({ex['before']['ch']}→{ex['after']['ch']}px, ▾ 사라짐)")

            page.screenshot(path=str(SHOTS / f"v141-card-expanded-{width}-{scheme}.png"), full_page=True)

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
            print()
            ctx.close()
        browser.close()

    print()
    if fails:
        print(f"FAILED {len(fails)}")
        for x in fails:
            print(" - " + x)
        return 1
    print("ALL v1.41 layout checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
