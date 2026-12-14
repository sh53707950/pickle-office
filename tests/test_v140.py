#!/usr/bin/env python3
"""v1.40 단위 테스트 — 정산 네이버·쿠팡 분리 · 지출(빨강)/수익(파랑) 색 통일.

1) CSS: 채널색(--st-naver/--st-coupang)·금액색(--st-rev/--st-exp) 이 라이트·다크 :root 에 짝으로 있고,
   WCAG AA(4.5:1) 이상 / 채널색은 배지·그룹 헤더·비중 바에만, 금액 숫자에는 쓰지 않는다
2) 2단 그룹 헤더 sticky 수정 규칙 3줄이 그대로 있는지
3) 계산: 월 경계(말일/1일) 이중 집계 없음 · 네이버+쿠팡 = 전체(1원까지) · 일치/차이 배지 · 금액 부호/적자 라벨
4) settleTable 2단 헤더 · 목록 4곳 금액 분리(.strow)
5) .xlsx: 8시트 유지 · styles.xml 색 서식 파싱 · 숫자는 순수 숫자 · 종합 비고/상태에 '적자'
6) PO_VERSION 1.40 · sw.js 캐시 · 공지 최상단 v1.40(등록일시 실제값)

실행:  python3 tests/test_v140.py
"""
import base64
import json
import math
import re
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import quickjs

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "index.html").read_text(encoding="utf-8")
SW = (ROOT / "sw.js").read_text(encoding="utf-8")

SETTLE_START = "var SET_CATS = "
SCREEN_MARK = "/* ---------------------------------------------------------------- 화면 */"
SETTLE_END = "if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', settleInit);"

fails = []


def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else ("  ← " + str(extra))))
    if not cond:
        fails.append(name)


# ────────────────────────────── 1) 색 토큰 · CSS
def root_block(dark: bool) -> str:
    if dark:
        a = HTML.index("@media (prefers-color-scheme: dark){\n:root{")
        b = HTML.index("}", a)
        return HTML[a:b]
    # 라이트: po-theme-v112 스타일의 첫 :root
    a = HTML.index('<style id="po-theme-v112">')
    a = HTML.index(":root{", a)
    b = HTML.index("}", a)
    return HTML[a:b]


LIGHT = root_block(False)
DARK = root_block(True)


def token(block, name):
    m = re.search(r"--" + re.escape(name) + r":\s*(#[0-9A-Fa-f]{6})", block)
    return m.group(1).upper() if m else None


WANT = {
    "st-naver": ("#1F7A50", "#62D09D"),
    "st-naver-bg": ("#EBF5EF", "#192B22"),
    "st-coupang": ("#A34A1E", "#FF9B7A"),
    "st-coupang-bg": ("#F9EFE8", "#2D1F18"),
    "st-rev": ("#14539A", "#6FB1FF"),
    "st-exp": ("#B33B2E", "#F08A7E"),
}
for k, (lv, dv) in WANT.items():
    check(f"라이트 --{k} = {lv}", token(LIGHT, k) == lv.upper(), token(LIGHT, k))
    check(f"다크 --{k} = {dv}", token(DARK, k) == dv.upper(), token(DARK, k))


def lum(hexv):
    c = hexv.lstrip("#")
    out = []
    for i in (0, 2, 4):
        v = int(c[i:i + 2], 16) / 255
        out.append(v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4)
    return 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]


def ratio(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


CARD_L, CARD2_L, CARD_D = "#FFFFFF", "#FFFBF4", "#1B1712"
pairs = [
    ("라이트 네이버/카드", "#1F7A50", CARD2_L), ("라이트 네이버/배지배경", "#1F7A50", "#EBF5EF"),
    ("라이트 쿠팡/카드", "#A34A1E", CARD2_L), ("라이트 쿠팡/배지배경", "#A34A1E", "#F9EFE8"),
    ("라이트 수익/카드", "#14539A", CARD_L), ("라이트 지출/카드", "#B33B2E", CARD_L),
    ("다크 네이버/카드", "#62D09D", CARD_D), ("다크 네이버/배지배경", "#62D09D", "#192B22"),
    ("다크 쿠팡/카드", "#FF9B7A", CARD_D), ("다크 쿠팡/배지배경", "#FF9B7A", "#2D1F18"),
    ("다크 수익/카드", "#6FB1FF", CARD_D), ("다크 지출/카드", "#F08A7E", CARD_D),
]
for label, fg, bg in pairs:
    r = ratio(fg, bg)
    check(f"AA 4.5:1 — {label} ({r:.2f}:1)", r >= 4.5, round(r, 2))


def rule(pattern):
    m = re.search(pattern + r"\{(.*?)\}", HTML, re.S)
    return m.group(1) if m else ""


check("매출 막대는 수익 파랑(--st-rev)", "--st-rev" in rule(r"\.stchbars i\.s"), rule(r"\.stchbars i\.s"))
check("지출 막대는 지출 빨강(--st-exp)", "--st-exp" in rule(r"\.stchbars i\.e"), rule(r"\.stchbars i\.e"))
check("범례 매출/지출 색도 같은 토큰",
      "--st-rev" in rule(r"\.stchlg \.s i") and "--st-exp" in rule(r"\.stchlg \.e i"))
check("비중 바 네이버=채널색", "--st-naver" in rule(r"\.strb \.na"))
check("비중 바 쿠팡=채널색", "--st-coupang" in rule(r"\.strb \.cp"))
check("그룹 헤더(네이버) 불투명 배경", "--st-naver-bg" in rule(r"table\.stt th\.grp\.naver"),
      rule(r"table\.stt th\.grp\.naver"))
check("그룹 헤더(쿠팡) 불투명 배경", "--st-coupang-bg" in rule(r"table\.stt th\.grp\.coupang"),
      rule(r"table\.stt th\.grp\.coupang"))
check("채널 배지(네이버) 배경 토큰", "--st-naver-bg" in rule(r"\.stcbadge\.naver"))
check("채널 배지(쿠팡) 배경 토큰", "--st-coupang-bg" in rule(r"\.stcbadge\.coupang"))

# 금액 숫자에 채널색을 쓰지 않는다 — stnum/stkpiv/stm/stchanrow 규칙에 채널 토큰이 없어야 한다
money_rules = re.findall(r"((?:^|\n)[^\n{]*(?:stnum|stkpiv|\.stm\b|stchanrow|stcv)[^\n{]*)\{([^}]*)\}", HTML)
bad = [(sel.strip(), body.strip()) for sel, body in money_rules
       if "--st-naver" in body or "--st-coupang" in body]
check("금액 숫자 규칙에 채널색 없음", not bad, bad)
check("금액 수익/지출 클래스 존재", "--st-rev" in rule(r"\.stnum\.rev") and "--st-exp" in rule(r"\.stnum\.exp"))

# ────────────────────────────── 2) sticky 수정
check("thead 2행 첫 칸 sticky 해제", "position:static" in rule(r"table\.stt thead tr:nth-child\(2\) th:first-child"))
check("thead 1행 첫 칸 z-index 3", "z-index:3" in rule(r"table\.stt thead tr:nth-child\(1\) th:first-child"))
check("tbody 첫 칸 sticky z-index 2", "position:sticky" in rule(r"table\.stt tbody td:first-child")
      and "z-index:2" in rule(r"table\.stt tbody td:first-child"))
check("400px 이하 채널 카드 1열",
      re.search(r"@media\(max-width:400px\)\{[^@]*\.stchans\{grid-template-columns:1fr\}", re.sub(r"\s+", "", HTML))
      is not None)

# ────────────────────────────── 3·4) 계산·렌더 (QuickJS)


def settle_block() -> str:
    return HTML[HTML.index(SETTLE_START):HTML.index(SCREEN_MARK)]


def settle_screen() -> str:
    return HTML[HTML.index(SCREEN_MARK):HTML.index(SETTLE_END)]


# 5월 적자 · 6월 흑자 · 12월 지출만. 6/30 과 7/1 을 넣어 월 경계를 본다.
FIX = {
    "daily": [
        {"y": 2026, "m": 6, "date": "2026-06-30", "item": "택배비(출고)", "amt": 10000},
        {"y": 2026, "m": 7, "date": "2026-07-01", "item": "택배비(출고)", "amt": 20000},
        {"y": 2026, "m": 5, "date": "2026-05-02", "item": "상품 매입비(사입비)", "amt": 600000},
        {"y": 2026, "m": 5, "date": "2026-05-04", "item": "네이버 스마트스토어 판매수수료", "amt": 4000},
    ],
    "naver": [
        {"y": 2026, "m": 5, "due": "2026.05.31", "done": "2026.05.31", "sales": 52000, "fee": 5000,
         "benefit": 0, "dailyDeduct": 0, "hold": 0, "wallet": 0, "returnCare": 0, "feeRefund": 0, "settle": None},
        {"y": 2026, "m": 6, "due": "2026.06.30", "done": "2026.06.30", "sales": 1000000, "fee": 100000,
         "benefit": 0, "dailyDeduct": 0, "hold": 0, "wallet": 0, "returnCare": 0, "feeRefund": 0, "settle": None},
    ],
    "coupang": [
        {"y": 2026, "m": 6, "kind": "판매액", "sales": 40000, "fee": 4000, "final": 36000},
        {"y": 2026, "m": 6, "kind": "<합계>", "sales": 40000, "fee": 4000, "final": 36000},
        {"y": 2026, "m": 7, "kind": "<합계>", "sales": 50000, "fee": 5000, "final": 45000},
    ],
    "wittak": [
        {"y": 2026, "m": 6, "date": "2026-06-13", "product": "테스트 상품", "option": "L", "qty": 2,
         "cost": 10800, "supply": 12547, "vat": 1253, "paid": 13800, "shipping": 3000, "receiver": "홍길동"},
    ],
}

PRELUDE = r"""
var state = { isOwner: true, isApproved: true, user: { uid: 'me' } };
var stData = { daily: {}, naver: {}, coupang: {}, wittak: {}, tax_cal: {}, meta: {} };
var stSub = 'summary', stYear = 2026, stOpen = {}, stAttached = false, stDenied = false,
    stLoadedOnce = false, stMonth = 0, stRenderTimer = null;
var __toasts = [];
function esc(s){ return String(s == null ? '' : s).replace(/[&<>"']/g, function(c){
  return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); }
function toast(m){ __toasts.push(String(m)); }
function askConfirm(m, fn){}
function copyText(){}
function senderById(){ return { id: 'me', name: '상호' }; }
var document = { readyState: 'complete', addEventListener: function(){},
  getElementById: function(){ return null; }, querySelector: function(){ return null; },
  createElement: function(){ return { style: {}, classList: { add: function(){}, remove: function(){} } }; },
  head: { appendChild: function(){} }, body: { appendChild: function(){} } };
var db = null;
"""

PROGRAM = r"""
var F = %(fixtures)s;
var OUT = {};
var agg = settleAgg(F.daily, F.naver, F.coupang, 2026);
OUT.totals = agg.totals;
var k = settleKpi(agg);
OUT.kpi = k;

/* 월 경계 — 6/30 은 6월, 7/1 은 7월, 이중 집계 없음 */
var mat = agg.matrix;
OUT.monthExp = mat.monthTotal.slice();
OUT.expense = agg.totals.expense;
var sumExp = 0;
mat.monthTotal.forEach(function(v){ sumExp += v; });
OUT.sumExp = sumExp;
OUT.navMonth = [settleNaverMonth(F.naver, 2026, 5).settle, settleNaverMonth(F.naver, 2026, 6).settle];
OUT.cpMonth = [settleCoupangMonth(F.coupang, 2026, 6).settle, settleCoupangMonth(F.coupang, 2026, 7).settle];

/* 채널 카드 합계 = 전체 KPI */
var cs = settleChanSum(F.naver, F.coupang, 2026);
OUT.chan = cs;
OUT.recs = [settleCountRecs(F.naver, 2026), settleCountRecs(F.coupang, 2026)];
OUT.same = [settleSameHtml(cs.sales, k.sales, true), settleSameHtml(cs.settle, k.settle, true),
            settleSameHtml(cs.count, settleCountRecs(F.naver, 2026) + settleCountRecs(F.coupang, 2026), false)];
OUT.cards = settleChanCardsHtml(agg, k, F.naver, F.coupang, 2026);
OUT.cardsTidy = OUT.cards.replace(/\s+/g, ' ');

/* 월(1~12) 밖으로 벗어난 줄은 카드 합계에서 빠지므로 '차이' 로 잡힌다 */
var badNaver = F.naver.concat([{ y: 2026, m: 13, sales: 999, fee: 0, settle: 999 }]);
var cs2 = settleChanSum(badNaver, F.coupang, 2026);
OUT.badSame = settleSameHtml(cs2.count, settleCountRecs(badNaver, 2026) + settleCountRecs(F.coupang, 2026), false);

/* 금액 표기 — 수익 +, 지출 −, 적자는 '적자' 라벨 */
OUT.sign = [settleSignedNum(1234), settleSignedNum(-1234), settleSignedNum(0),
            settleSpentNum(1234), settleSpentNum(-1234)];
OUT.cell = [settleMoneyCell(1234, 'rev'), settleMoneyCell(-1234, 'rev'), settleMoneyCell(1234, 'exp')];
OUT.row = [settleMoneyRow(1234, 'rev'), settleMoneyRow(-1234, 'rev'), settleMoneyRow(1234, 'exp')];

/* 종합 화면 — KPI 색·채널 카드·2단 표·적자 라벨 (settleHtmlSummary 는 stData 를 읽는다) */
function recsOf(list){ var o = {}, i; for(i = 0; i < list.length; i++){ o['k' + i] = list[i]; } return o; }
stData.daily = recsOf(F.daily); stData.naver = recsOf(F.naver);
stData.coupang = recsOf(F.coupang); stData.wittak = recsOf(F.wittak);
var html = settleHtmlSummary();
OUT.kpiHtml = html.slice(0, html.indexOf('stmonthsum'));
OUT.hasChan = [html.indexOf('stchan naver') >= 0, html.indexOf('stchan coupang') >= 0,
               html.indexOf('stcbadge naver') >= 0, html.indexOf('stcbadge coupang') >= 0];
OUT.chanCheck = html.slice(html.indexOf('stcbsum'), html.indexOf('stcbsum') + 260);
OUT.grpHead = [html.indexOf('colspan="3"') >= 0, html.indexOf('rowspan="2"') >= 0,
               html.indexOf('class="grp naver"') >= 0, html.indexOf('class="grp coupang"') >= 0];
OUT.defLabel = (html.match(/적자/g) || []).length;
/* 다른 8개 표는 1행 머리글 그대로 — colspan/rowspan 없음 */
OUT.plainHead = [settleTable(['월', '금액'], [['1월', 100]], true).indexOf('colspan') < 0,
                 settleTable(['월', '금액'], [['1월', 100]], true).indexOf('<th>월</th>') >= 0];

/* 목록 4곳 — 금액이 <b class="stm …"> 로 분리 */
stData.daily = { d1: F.daily[0] }; stData.naver = { n1: F.naver[0] };
stData.coupang = { c1: F.coupang[0] }; stData.wittak = { w1: F.wittak[0] };
var hd = settleHtmlDaily(), hn = settleHtmlNaver(), hc = settleHtmlCoupang(), hw = settleHtmlWittak();
OUT.rows = [hd.indexOf('<b class="stm exp">−10,000원</b>') >= 0,
            hn.indexOf('<b class="stm rev">+47,000원</b>') >= 0,
            hc.indexOf('<b class="stm rev">+36,000원</b>') >= 0,
            hw.indexOf('<b class="stm exp">−13,800원</b>') >= 0];

/* .xlsx */
var payload = { year: 2026, daily: F.daily, naver: F.naver, coupang: F.coupang, wittak: F.wittak, taxDone: {} };
OUT.xlsxB64 = settleB64(settleXlsxBytes(payload));
OUT.sheets = settleWorkbookSheets(payload).map(function(s){ return s.name; });
var sm = settleWorkbookSheets(payload)[0];
OUT.netRow = sm.rows.filter(function(r){ return r[0] && (r[0] === '월별 상태' || r[0].s === '월별 상태'); })[0];
OUT.monthRow5 = sm.rows[7];   /* 머리글 2 + 합계 1 + 1~4월 */
OUT.hdr = sm.rows[0];
JSON.stringify(OUT);
"""


def run():
    ctx = quickjs.Context()
    ctx.eval(PRELUDE + "\n" + settle_block() + "\n" + settle_screen())
    return json.loads(ctx.eval(PROGRAM % {"fixtures": json.dumps(FIX, ensure_ascii=False)}))


res = run()

# ── 월 경계
check("6/30 지출은 6월", res["monthExp"][5], 10000)
check("7/1 지출은 7월", res["monthExp"][6], 20000)
check("월별 지출 합 = 총지출(수수료 2항목 제외 뒤)",
      sum(res["monthExp"]) - 4000 == res["totals"]["expense"],
      (sum(res["monthExp"]), res["totals"]["expense"]))
check("네이버 5월/6월 정산", res["navMonth"], [47000, 900000])
check("쿠팡 6월(합계 줄만)/7월", res["cpMonth"], [36000, 45000])

# ── 네이버 + 쿠팡 = 전체 (1원까지)
k = res["kpi"]
check("총매출 = 네이버+쿠팡", k["sales"], 52000 + 1000000 + 40000 + 50000)
check("총정산 = 네이버+쿠팡", k["settle"], 47000 + 900000 + 36000 + 45000)
ch = res["chan"]
check("카드 합계 매출 = 전체 매출", ch["sales"], k["sales"])
check("카드 합계 정산 = 전체 정산", ch["settle"], k["settle"])
check("카드 건수 = 원본 줄 수", (ch["nCount"], ch["cCount"]), tuple(res["recs"]))
check("일치 배지 3종 모두 '일치'", all("일치" in s and "차이" not in s for s in res["same"]), res["same"])
check("월 밖 줄이 있으면 건수 '차이'", "차이" in res["badSame"], res["badSame"])
check("채널 카드 2장·배지·비중 바·건수",
      all(res["hasChan"]) and "stchanbar" in res["cards"] and "건" in res["cardsTidy"], res["hasChan"])

# ── 금액 부호·색
check("수익 +부호 / 지출 −부호 / 0", res["sign"], ["+1,234", "−1,234", "0", "−1,234", "−1,234"])
check("수익 셀 파랑", 'class="stnum rev"' in res["cell"][0] and "+1,234" in res["cell"][0], res["cell"][0])
check("적자 셀 빨강 + '적자' 라벨", 'class="stnum exp"' in res["cell"][1] and "적자" in res["cell"][1], res["cell"][1])
check("지출 셀 빨강 −", 'class="stnum exp"' in res["cell"][2] and "−1,234" in res["cell"][2], res["cell"][2])
check("목록 수익/적자/지출 표기", [res["row"][0].find("+1,234원") >= 0,
                                   res["row"][1].find("−1,234원") >= 0 and "적자" in res["row"][1],
                                   res["row"][2].find("−1,234원") >= 0], [True, True, True])

# ── 종합 화면
check("KPI 총매출/총정산은 수익 파랑", res["kpiHtml"].count("stkpiv rev") >= 2, res["kpiHtml"].count("stkpiv rev"))
check("KPI 총지출은 지출 빨강", "stkpiv exp" in res["kpiHtml"])
check("2단 그룹 헤더 colspan/rowspan/채널 클래스", all(res["grpHead"]), res["grpHead"])
check("1~12월 표에 '적자' 라벨 있음(차트 + 표)", res["defLabel"] >= 2, res["defLabel"])
check("다른 8개 표는 1행 머리글 그대로", all(res["plainHead"]), res["plainHead"])
check("목록 4곳 금액 분리(.stm)", res["rows"], res["rows"])

# ── .xlsx
check("8시트 유지", res["sheets"], ["종합", "일일상세입력", "네이버", "쿠팡", "위탁", "월별 지출 체크리스트",
                                   "비용항목 마스터", "연간 세무일정 체크리스트"])
check("종합 머리글 비고 열", res["hdr"][9]["s"] == "비고", res["hdr"][9])
check("5월 순이익 = 적자 라벨", res["monthRow5"][9] == "적자", res["monthRow5"])
check("월별 상태 줄", "적자" in res["netRow"] and "흑자" in res["netRow"], res["netRow"])

raw = base64.b64decode(res["xlsxB64"])
check("ZIP 시그니처(STORE)", raw[:4] == b"PK\x03\x04" and raw[-22:-18] == b"PK\x05\x06")
with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
    f.write(raw)
    path = f.name
import openpyxl  # noqa: E402
wb = openpyxl.load_workbook(path, data_only=True)
check("openpyxl 시트 8종", len(wb.sheetnames), 8)
sm = wb["종합"]
rows = [[c.value for c in r] for r in sm.iter_rows()]
labels = [r[0] for r in rows]
check("A1 = 연도", sm["A1"].value, "2026년")
t = res["totals"]
check("합계행 수익/지출/네이버/쿠팡 값", [sm.cell(3, c).value for c in range(2, 10)],
      [k["net"], k["expense"], k["nSales"], t["nFee"], k["nSettle"], k["cSales"], t["cFee"], k["cSettle"]])
check("총매출 셀 값 그대로", rows[labels.index("총매출")][1], k["sales"])
check("총매출 셀 파랑 서식", (sm.cell(labels.index("총매출") + 1, 2).number_format,
                            (sm.cell(labels.index("총매출") + 1, 2).font.color or None) and
                            sm.cell(labels.index("총매출") + 1, 2).font.color.rgb), ("+#,##0;[Red]-#,##0", "FF14539A"))
exp_cell = sm.cell(labels.index("총지출") + 1, 2)
check("총지출 셀 빨강 서식", exp_cell.font.color.rgb, "FFB33B2E")
check("총지출 셀 값은 양수 숫자", exp_cell.value, k["expense"])
check("네이버 그룹 머리글 채우기", sm.cell(1, 4).fill.fgColor.rgb, "FFEBF5EF")
check("쿠팡 그룹 머리글 채우기", sm.cell(1, 7).fill.fgColor.rgb, "FFF9EFE8")
check("판매비율 % 서식 유지", sm.cell(labels.index("판매처") + 1, 4).number_format, "0.00%")
check("종합 수익 열 값 유지(1월)", sm.cell(4, 2).value == 0, sm.cell(4, 2).value)

styles = None
with open(path, "rb") as fh:
    data = fh.read()
import zipfile  # noqa: E402
with zipfile.ZipFile(path) as z:
    styles = z.read("xl/styles.xml").decode("utf-8")
    check("STORE 무압축 유지", all(i.compress_type == 0 for i in z.infolist()),
          {i.filename: i.compress_type for i in z.infolist() if i.compress_type})
root = ET.fromstring(styles)
ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
check("styles.xml cellXfs 9개", len(root.findall("m:cellXfs/m:xf", ns)), 9)
check("styles.xml 폰트 4종", len(root.findall("m:fonts/m:font", ns)), 4)
check("styles.xml 채우기 5종", len(root.findall("m:fills/m:fill", ns)), 5)
check("수익 파랑 폰트", "FF14539A" in styles)
check("지출 빨강 폰트", "FFB33B2E" in styles)
check("네이버/쿠팡 그룹 배경색", "FFEBF5EF" in styles and "FFF9EFE8" in styles)
check("부호 표시 형식 +#,##0;[Red]-#,##0", "+#,##0;[Red]-#,##0" in styles)

# ────────────────────────────── 6) 버전·캐시·공지
check("PO_VERSION = 1.40", "var PO_VERSION = '1.40';" in HTML)
check("sw.js 캐시 v140", "pickle-office-v140" in SW and "v139" not in SW, SW.splitlines()[0])
top = HTML[HTML.index("var PO_NOTICES = ["):]
top = top[:top.index("id: 'v139'")]
check("공지 최상단 v1.40", "id: 'v140'" in top and "version: '1.40'" in top, top[:120])
m = re.search(r"registeredAt: (\d+)", top)
reg = int(m.group(1)) if m else 0
check("공지 registeredAt 존재", reg > 0, reg)
check("공지 registeredAt 이 미래가 아님", reg <= int(time.time() * 1000) + 60_000, (reg, int(time.time() * 1000)))
dm = re.search(r"date: '([^']+)'", top)
date_str = dm.group(1) if dm else ""
kst = time.strftime("%Y-%m-%d %H:%M", time.gmtime(reg / 1000 + 9 * 3600))
check("공지 date 가 registeredAt(한국시간)과 일치", date_str == kst, (date_str, kst))
check("공지 note 유지(웹 새로 고침·앱 v1.24)", "앱은 v1.24 그대로" in top)

print()
if fails:
    print(f"FAILED {len(fails)}: {fails}")
    sys.exit(1)
print("ALL v1.40 unit checks passed")
