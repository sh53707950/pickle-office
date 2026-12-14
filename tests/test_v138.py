#!/usr/bin/env python3
"""v1.38 단위 테스트 — ＋ 첨부 팝업에서 대장·부대장 삭제 · 팝업 메뉴 세로 스크롤.

1) mentionCandidates(): 대장·부대장(kind human)과 자리표시 이름은 빠지고 AI 비서만 남는다
2) mentionNames(): 대장·부대장 이름은 그대로 남아 말풍선 @멘션 강조가 유지된다
3) CSS: #plusSheet .ps-sheet 는 touch-action:pan-y (none 아님), .ps-bar 만 touch-action:none
4) openPlusSheet(): 열 때 scrollTop = 0
5) PO_VERSION / sw.js 캐시 / 공지 최상단 v1.38

실행:  python3 tests/test_v138.py
"""
import re
import sys
from pathlib import Path

import quickjs

ROOT = Path(__file__).resolve().parent.parent
HTML_TEXT = (ROOT / "index.html").read_text(encoding="utf-8")
SW = (ROOT / "sw.js").read_text(encoding="utf-8")

START = "var mentionTarget = '@all';"
END = "function mentionLabel(v){"

fails = []


def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else ("  ← " + str(extra))))
    if not cond:
        fails.append(name)


def mention_block() -> str:
    a = HTML_TEXT.index(START)
    b = HTML_TEXT.index(END)
    return HTML_TEXT[a:b]


# 실제 참여인원(2026-12-15 RTDB office/assistants)과 같은 모양 + 자리표시 이름 1개
ASSISTANTS = [
    {"__key": "orvia", "name": "오르비아", "kind": "ai", "role": "총괄 비서", "order": 1},
    {"__key": "iruvia", "name": "이루비아", "kind": "ai", "role": "현장 비서", "order": 2},
    {"__key": "elUA", "name": "대장", "kind": "human", "role": "대장", "order": 5},
    {"__key": "a179", "name": "오르비아룸", "kind": "ai", "role": "사원", "order": 6},
    {"__key": "55d2", "name": "부대장", "kind": "human", "role": "과장", "order": 6},
    {"__key": "c9a3", "name": "565", "kind": "ai", "role": "사원", "order": 7},
    {"__key": "0bcd", "name": "뮤즈", "kind": "ai", "role": "사원", "order": 8},
    {"__key": "new1", "name": "새 인원", "kind": "human", "role": "참여자", "order": 9},
    {"__key": "old1", "name": "대장", "kind": None, "role": "대장", "order": 10},   # kind 없는 옛 카드
]

PRELUDE = """
var __me = { id: 'me', name: '대장' };
var __assist = ASSISTANTS_PLACEHOLDER;
function senderById(){ return __me; }
function astDisplayList(){ return __assist; }
function astIsMine(a){ return false; }
"""

POSTLUDE = """
function __names(list){ return list.map(function(c){ return c.name; }); }
var __out = {
  candMe: __names(mentionCandidates()),
  namesMe: mentionNames(),
};
__me = { id: 'iruvia', name: '이루비아' };
__out.candIruvia = __names(mentionCandidates());
__out.namesIruvia = mentionNames();
__out;
"""


def run_js():
    import json
    src = (PRELUDE.replace("ASSISTANTS_PLACEHOLDER", "JSON.parse(%r)" % json.dumps(ASSISTANTS))
           + mention_block() + POSTLUDE)
    return json.loads(quickjs.Context().eval(src).json())


res = run_js()

# 1) 대장 시점: 답할 비서 목록에 대장·부대장·자리표시 이름이 없다
cand = res["candMe"]
check("대장 시점 mentionCandidates 에 대장 없음", "대장" not in cand, cand)
check("대장 시점 mentionCandidates 에 부대장 없음", "부대장" not in cand, cand)
check("자리표시 이름(새 인원) 제외", "새 인원" not in cand, cand)
for nm in ("오르비아", "이루비아", "오르비아룸", "565", "뮤즈"):
    check(f"AI 비서 {nm} 유지", nm in cand, cand)
check("AI 비서만 남음(중복 없음)", len(cand) == len(set(cand)) == 5, cand)

# 2) mentionNames 는 대장·부대장 이름을 계속 인식(멘션 강조 유지)
names = res["namesMe"]
check("mentionNames 에 대장 유지(멘션 강조)", "대장" in names, names)
check("mentionNames 에 부대장 유지(멘션 강조)", "부대장" in names, names)
check("mentionNames 에 자리표시 이름 없음", "새 인원" not in names, names)
check("mentionNames 에 AI 비서 모두 포함", all(n in names for n in cand), names)

# 3) 다른 비서(이루비아) 시점에서도 같다
check("이루비아 시점: 대장·부대장 없음",
      "대장" not in res["candIruvia"] and "부대장" not in res["candIruvia"], res["candIruvia"])
check("이루비아 시점: 자기 이름(이루비아) 제외", "이루비아" not in res["candIruvia"], res["candIruvia"])
check("이루비아 시점: mentionNames 에 대장·부대장 유지",
      "대장" in res["namesIruvia"] and "부대장" in res["namesIruvia"], res["namesIruvia"])

# 4) CSS 검증
sheet_rule = re.search(r"#plusSheet \.ps-sheet\{(.*?)\}", HTML_TEXT, re.S).group(1)
sheet_css = re.sub(r"/\*.*?\*/", "", sheet_rule, flags=re.S)   # 주석 제외하고 실제 선언만 본다
bar_rule = re.search(r"(?<!poSplash )\.ps-bar\{(.*?)\}", HTML_TEXT, re.S).group(1)
check("ps-sheet: touch-action:pan-y", "touch-action:pan-y" in sheet_rule, sheet_rule[-120:])
check("ps-sheet: touch-action:none 없음", "touch-action:none" not in sheet_css, sheet_css[-120:])
check("ps-sheet: overflow-y:auto 유지", "overflow-y:auto" in sheet_rule, sheet_rule)
check("ps-sheet: overscroll-behavior-y:contain", "overscroll-behavior-y:contain" in sheet_rule, sheet_rule[-120:])
check("ps-sheet: -webkit-overflow-scrolling:touch", "-webkit-overflow-scrolling:touch" in sheet_rule, sheet_rule[-120:])
check("ps-sheet: max-height:82vh 유지", "max-height:82vh" in sheet_rule, sheet_rule)
check(".ps-bar: touch-action:none (아래로 닫기 유지)", "touch-action:none" in bar_rule, bar_rule)

# 5) openPlusSheet 스크롤 초기화
check("openPlusSheet 에서 scrollTop = 0", "sheet.scrollTop = 0" in HTML_TEXT)

# 6) 버전·캐시·공지
check("PO_VERSION = 1.38", "var PO_VERSION = '1.38';" in HTML_TEXT)
check("sw.js 캐시 pickle-office-v138", "pickle-office-v138" in SW and "v137" not in SW)
top = HTML_TEXT[HTML_TEXT.index("var PO_NOTICES = ["):]
top = top[:top.index("id: 'v137'")]
check("공지 최상단 v1.38", "id: 'v138'" in top and "version: '1.38'" in top)
m = re.search(r"registeredAt: (\d+)", top)
check("공지 registeredAt 이 실제 과거 시각", bool(m) and int(m.group(1)) < 1797263819000 + 3600 * 1000, m and m.group(1))
check("공지 date 표기", "date: '2026-12-15 00:56'" in top)

print()
if fails:
    print(f"FAILED {len(fails)}: {fails}")
    sys.exit(1)
print("ALL v1.38 unit checks passed")
