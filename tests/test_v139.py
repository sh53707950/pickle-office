#!/usr/bin/env python3
"""v1.39 단위 테스트 — ＋ 첨부 팝업 버튼식(컴팩트) 개편.

1) HTML: #psTargets 가 .ps-grid 컨테이너, 첨부 3버튼이 .ps-grid-3 한 줄 3열
2) CSS: .ps-grid (auto-fit 2~3열), .ps-grid-3 (repeat(3,1fr)), 컴팩트 .ps-item,
        선택 강조(.on), 댓글 모드 한 줄(.ps-wide), 기존 touch-action·overflow 유지
3) renderSenders(): 버튼 그리드 렌더 · data-target 유지(@all + AI 비서) · .on 토글 유지
4) 회귀: mentionCandidates()(사람·대장/부대장 제외) · mentionNames()(@대장·@부대장 강조) ·
        data-act 이벤트 바인딩(bindPlusSheet) · openPlusSheet() scrollTop=0
5) PO_VERSION / sw.js 캐시 / 공지 최상단 v1.39 (등록일시가 실제 과거 시각)

실행:  python3 tests/test_v139.py
"""
import json
import re
import sys
import time
from pathlib import Path

import quickjs

ROOT = Path(__file__).resolve().parent.parent
HTML_TEXT = (ROOT / "index.html").read_text(encoding="utf-8")
SW = (ROOT / "sw.js").read_text(encoding="utf-8")

START = "var mentionTarget = '@all';"
END = "function mentionLabel(v){"

fails = []


def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + ("   " if cond else ("  ← " + str(extra))))
    if not cond:
        fails.append(name)


def mention_block() -> str:
    a = HTML_TEXT.index(START)
    b = HTML_TEXT.index(END)
    return HTML_TEXT[a:b]


def sender_block() -> str:
    """renderSenders ~ setMentionTarget (답할 비서 버튼 렌더 부분)"""
    a = HTML_TEXT.index("function renderSenders(){")
    b = HTML_TEXT.index("function setMentionTarget(v){")
    return HTML_TEXT[a:b]


# 실제 RTDB office/assistants (2026-12-15) 와 같은 모양 + 자리표시 이름 1개
ASSISTANTS = [
    {"__key": "orvia", "name": "오르비아", "kind": "ai", "role": "총괄 비서", "order": 1, "emoji": "🟣"},
    {"__key": "iruvia", "name": "이루비아", "kind": "ai", "role": "현장 비서", "order": 2, "emoji": "🔵"},
    {"__key": "elUA", "name": "대장", "kind": "human", "role": "대장", "order": 5, "emoji": "👑"},
    {"__key": "a179", "name": "오르비아룸", "kind": "ai", "role": "사원", "order": 6, "emoji": "🟣"},
    {"__key": "55d2", "name": "부대장", "kind": "human", "role": "과장", "order": 6, "emoji": "👤"},
    {"__key": "c9a3", "name": "565", "kind": "ai", "role": "사원", "order": 7, "emoji": "👤"},
    {"__key": "0bcd", "name": "뮤즈", "kind": "ai", "role": "사원", "order": 8, "emoji": "🤖"},
]

PRELUDE = """
var __me = { id: 'me', name: '대장' };
var __assist = ASSISTANTS_PLACEHOLDER;
var __mentionTarget = '@all';
function senderById(){ return __me; }
function astDisplayList(){ return __assist; }
function astIsMine(a){ return false; }
function esc(s){ return String(s == null ? '' : s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }
var __box = null;
function $(sel){ if(String(sel).indexOf('#psTargets') === 0 || sel === '#psTargets'){ return __box; } return null; }
"""

POSTLUDE = """
function __names(list){ return list.map(function(c){ return c.name; }); }
var __out = { candMe: __names(mentionCandidates()), namesMe: mentionNames() };
__me = { id: 'iruvia', name: '이루비아' };
__out.candIruvia = __names(mentionCandidates());
__out.namesIruvia = mentionNames();
__out;
"""


def run_js():
    src = (PRELUDE.replace("ASSISTANTS_PLACEHOLDER", "JSON.parse(%r)" % json.dumps(ASSISTANTS))
           + mention_block() + POSTLUDE)
    return json.loads(quickjs.Context().eval(src).json())


res = run_js()

# ── 1) 회귀: 답할 비서 후보/멘션 이름
cand = res["candMe"]
check("대장 시점 mentionCandidates 에 대장 없음", "대장" not in cand, cand)
check("대장 시점 mentionCandidates 에 부대장 없음", "부대장" not in cand, cand)
for nm in ("오르비아", "이루비아", "오르비아룸", "565", "뮤즈"):
    check(f"AI 비서 {nm} 유지", nm in cand, cand)
check("AI 비서만 남음(중복 없음)", len(cand) == len(set(cand)) == 5, cand)
check("mentionNames 에 대장 유지(멘션 강조)", "대장" in res["namesMe"], res["namesMe"])
check("mentionNames 에 부대장 유지(멘션 강조)", "부대장" in res["namesMe"], res["namesMe"])
check("이루비아 시점: 대장·부대장 없음",
      "대장" not in res["candIruvia"] and "부대장" not in res["candIruvia"], res["candIruvia"])
check("이루비아 시점: 자기 이름 제외", "이루비아" not in res["candIruvia"], res["candIruvia"])

# ── 2) HTML 구조: 그리드 컨테이너 + 첨부 3버튼 1행
sheet_html = HTML_TEXT[HTML_TEXT.index('<div id="plusSheet"'):]
sheet_html = sheet_html[:sheet_html.index('<div class="bubblepop"')]
check('#psTargets 가 .ps-grid 컨테이너', re.search(r'<div id="psTargets" class="ps-grid">', sheet_html) is not None, sheet_html[:300])
attach = re.search(r'<div class="ps-grid ps-grid-3"[^>]*id="psAttach">(.*?)</div>\s*</div>', sheet_html, re.S)
check("첨부 그룹 .ps-grid.ps-grid-3 존재", attach is not None)
acts = re.findall(r'data-act="(camera|media|file)"', sheet_html)
check("첨부 버튼 3개 — camera·media·file 순서 유지", acts == ["camera", "media", "file"], acts)
check("첨부 버튼이 세로 나열이 아님(그룹 안에 있음)", attach is not None and attach.group(1).count("data-act") == 3,
      attach.group(1)[:200] if attach else None)
check("첨부 라벨 컴팩트(촬영 · 사진·동영상 · 파일)",
      ">촬영<" in sheet_html and ">사진·동영상<" in sheet_html and ">파일<" in sheet_html, sheet_html[-400:])
check("옛 세로 리스트 라벨(카메라 촬영/파일 선택) 제거", "카메라 촬영" not in sheet_html and "파일 선택" not in sheet_html)
check("ps-bar 손잡이 유지", '<div class="ps-bar"><span></span></div>' in sheet_html)

# ── 3) CSS
def css_rule(sel_pattern, text=HTML_TEXT):
    m = re.search(sel_pattern + r"\{(.*?)\}", text, re.S)
    return m.group(1) if m else ""


grid = css_rule(r"\.ps-grid")
grid3 = css_rule(r"\.ps-grid\.ps-grid-3")
compact = css_rule(r"\.ps-grid \.ps-item")
wide = css_rule(r"\.ps-grid \.ps-item\.ps-wide")
sheet_rule = css_rule(r"#plusSheet \.ps-sheet")
sheet_css = re.sub(r"/\*.*?\*/", "", sheet_rule, flags=re.S)
bar_rule = css_rule(r"(?<!poSplash )\.ps-bar")

check(".ps-grid: display:grid", "display:grid" in grid, grid)
check(".ps-grid: auto-fit minmax (한 줄 2~3개)", "auto-fit" in grid and "minmax(" in grid, grid)
check(".ps-grid: gap 지정", "gap:" in grid, grid)
check(".ps-grid-3: 3열 고정", "repeat(3,1fr)" in grid3.replace(" ", ""), grid3)
check("컴팩트 버튼: 세로 배치(column)", "flex-direction:column" in compact, compact)
check("컴팩트 버튼: 아이콘 배경 제거(작은 칩)", "background:transparent" in css_rule(r"\.ps-grid \.ps-item \.ps-ic"),
      css_rule(r"\.ps-grid \.ps-item \.ps-ic"))
check("컴팩트 버튼: 테두리로 버튼 구분", "border:1px solid" in compact, compact)
on_rule = css_rule(r"\.ps-grid \.ps-item\.on")
check("선택 강조(.ps-grid .ps-item.on) 명확 — 테두리+배경", "background" in on_rule and "border-color" in on_rule, on_rule)
check("선택 ✓ 배지 위치 지정", "position:absolute" in css_rule(r"\.ps-grid \.ps-item \.ps-ck"))
check("댓글 모드 한 줄(.ps-wide)", "grid-column:1/-1" in wide.replace(" ", ""), wide)
check("기존 touch-action: ps-sheet pan-y 유지", "touch-action:pan-y" in sheet_rule, sheet_rule[-120:])
check("기존 touch-action: .ps-bar none 유지", "touch-action:none" in bar_rule, bar_rule)
check("기존 ps-sheet overflow-y:auto 유지", "overflow-y:auto" in sheet_rule, sheet_rule)
check("기존 ps-sheet overscroll-behavior-y:contain 유지", "overscroll-behavior-y:contain" in sheet_rule)

# ── 4) renderSenders / 이벤트 바인딩 / 스크롤 초기화
send = sender_block()
check("renderSenders 가 컴팩트 그리드로 렌더(.ps-grid 보정)", "ps-grid" in send, send[:200])
check("renderSenders: @all 버튼 유지", "data-target=\"@all\"" in send)
check("renderSenders: AI 비서 버튼 유지", "cands.forEach" in send and "data-target=" in send)
check("renderSenders: .on 토글 유지", "classList.toggle('on'" in send)
check("renderSenders: 댓글 모드 고정 1버튼(ps-wide)", "ps-wide" in send)
check("이벤트 위임 그대로(.ps-item[data-target]/[data-act])",
      "e.target.closest('.ps-item')" in HTML_TEXT and "data-act" in HTML_TEXT)
check("bindPlusSheet 바인딩 호출 유지", "bindPlusSheet()" in HTML_TEXT)
for act in ("camera", "media", "file"):
    check(f"data-act={act} → #${act}Input 클릭", f"act === '{act}'" in HTML_TEXT)
check("openPlusSheet 에서 scrollTop = 0", "sheet.scrollTop = 0" in HTML_TEXT)
check("setMentionTarget 이 #plusSheet .ps-item[data-target] 토글", "#plusSheet .ps-item[data-target]" in HTML_TEXT)

# ── 5) 버전·캐시·공지
check("PO_VERSION = 1.39", "var PO_VERSION = '1.39';" in HTML_TEXT)
check("sw.js 캐시 pickle-office-v139", "pickle-office-v139" in SW and "v138" not in SW, SW.splitlines()[0])
top = HTML_TEXT[HTML_TEXT.index("var PO_NOTICES = ["):]
top = top[:top.index("id: 'v138'")]
check("공지 최상단 v1.39", "id: 'v139'" in top and "version: '1.39'" in top, top[:200])
m = re.search(r"registeredAt: (\d+)", top)
reg = int(m.group(1)) if m else 0
check("공지 registeredAt 존재", reg > 0, m and m.group(1))
check("공지 registeredAt 이 미래가 아님", reg > 0 and reg <= int(time.time() * 1000) + 60_000,
      (reg, int(time.time() * 1000)))
check("공지 registeredAt 이 최근(24시간 이내)", reg >= int(time.time() * 1000) - 24 * 3600 * 1000, reg)
dm = re.search(r"date: '([^']+)'", top)
date_str = dm.group(1) if dm else ""
# 등록일시(ms)를 한국시간(HH:MM)으로 바꾼 값과 공지 date 표기가 같아야 한다
kst = time.strftime("%Y-%m-%d %H:%M", time.gmtime(reg / 1000 + 9 * 3600))
check("공지 date 표기가 registeredAt(한국시간)과 일치", date_str == kst, (date_str, kst))
check("공지 note 유지(웹 새로 고침·앱 v1.24)", "앱은 v1.24 그대로" in top, top[-200:])

print()
if fails:
    print(f"FAILED {len(fails)}: {fails}")
    sys.exit(1)
print("ALL v1.39 unit checks passed")
