#!/usr/bin/env python3
"""v1.37 단위 테스트 — 정산 입력 권한 완화(byUid) · 종합 KPI 5종 · 월별 시계열(자료 없음/적자) ·
지출 대분류 11개 합계 · .xlsx 종합 요약표(퍼센트 서식) 검증.

index.html 에서 정산 함수를 그대로 잘라내 QuickJS 로 돌리고(DOM·Firebase 최소 스텁),
만들어진 .xlsx 는 openpyxl 로 실제 파싱한다.
실행:  python3 tests/test_v137.py
"""
import base64
import json
import sys
import tempfile
from pathlib import Path

import quickjs

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "index.html").read_text(encoding="utf-8")

SETTLE_START = "var SET_CATS = "
SCREEN_MARK = "/* ---------------------------------------------------------------- 화면 */"
SETTLE_END = "if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', settleInit);"


def settle_block() -> str:
    a = HTML.index(SETTLE_START)
    b = HTML.index(SCREEN_MARK)
    return HTML[a:b]


def settle_screen() -> str:
    a = HTML.index(SCREEN_MARK)
    b = HTML.index(SETTLE_END)
    return HTML[a:b]


# 2026년 모양: 1~4월 자료 없음 · 5월 적자 · 6월 흑자 · 12월 지출만(적자)
FIXTURES = {
    "daily": [
        {"y": 2026, "m": 5, "date": "2026-05-02", "item": "상품 매입비(사입비)", "amt": 600000},
        {"y": 2026, "m": 5, "date": "2026-05-03", "item": "택배비(출고)", "amt": 20000},
        {"y": 2026, "m": 5, "date": "2026-05-04", "item": "네이버 스마트스토어 판매수수료", "amt": 10000},
        {"y": 2026, "m": 5, "date": "2026-05-05", "item": "쿠팡 판매수수료", "amt": 5000},
        {"y": 2026, "m": 6, "date": "2026-06-02", "item": "상품 매입비(사입비)", "amt": 100000},
        {"y": 2026, "m": 6, "date": "2026-06-03", "item": "택배비(출고)", "amt": 10000},
        {"y": 2026, "m": 6, "date": "2026-06-04", "item": "네이버 스마트스토어 판매수수료", "amt": 4000},
        {"y": 2026, "m": 12, "date": "2026-12-01", "item": "사무용품·소모품비", "amt": 4000},
    ],
    "naver": [
        {"y": 2026, "m": 5, "due": "2026.05.12", "done": "2026.05.12", "sales": 52000, "fee": 5000,
         "benefit": 0, "dailyDeduct": 0, "hold": 0, "wallet": 0, "returnCare": 0, "feeRefund": 0, "settle": None},
        {"y": 2026, "m": 6, "due": "2026.06.12", "done": "2026.06.12", "sales": 1000000, "fee": 100000,
         "benefit": 0, "dailyDeduct": 0, "hold": 0, "wallet": 0, "returnCare": 0, "feeRefund": 0, "settle": None},
    ],
    "coupang": [
        {"y": 2026, "m": 6, "kind": "<합계>", "period": "2026-06-01~2026-06-30", "sales": 50000,
         "fee": 5000, "final": 45000},
    ],
    "wittak": [],
}

PRELUDE = r"""
var state = { isOwner: false, isApproved: false, user: null };
var stData = { daily: {}, naver: {}, coupang: {}, wittak: {}, tax_cal: {}, meta: {} };
var stSub = 'summary', stYear = 2026, stOpen = {}, stAttached = false, stDenied = false,
    stLoadedOnce = false, stMonth = 0, stRenderTimer = null;
var __writes = [], __toasts = [], __removes = [];
function esc(s){ return String(s == null ? '' : s).replace(/[&<>"']/g, function(c){
  return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); }
function toast(m){ __toasts.push(String(m)); }
function askConfirm(m, fn){ __toasts.push('confirm: ' + m); }
function copyText(){}
function senderById(){ return { id: state.isOwner ? 'me' : 'u1', name: state.isOwner ? '상호' : '참여자' }; }
var document = { readyState: 'complete', addEventListener: function(){},
  getElementById: function(){ return null; }, querySelector: function(){ return null; },
  createElement: function(){ return { style: {}, classList: { add: function(){}, remove: function(){} } }; },
  head: { appendChild: function(){} }, body: { appendChild: function(){} } };
function makeDb(){
  return { ref: function(path){
    return {
      push: function(obj){ __writes.push({ path: path, obj: JSON.parse(JSON.stringify(obj)) });
        return { key: 'K' + __writes.length, then: function(cb){ if(cb) cb(); return this; },
                 catch: function(){ return this; } }; },
      remove: function(){ __removes.push(path); return { then: function(cb){ if(cb) cb(); return this; },
        catch: function(){ return this; } }; },
      set: function(){ return { then: function(cb){ if(cb) cb(); return this; }, catch: function(){ return this; } }; },
      update: function(){ return { then: function(cb){ if(cb) cb(); return this; }, catch: function(){ return this; } }; },
      on: function(){ return function(){}; }, off: function(){}
    };
  } };
}
var db = null;
"""

PROGRAM = r"""
var F = %(fixtures)s;
var OUT = {};

/* 1) KPI 5종 */
var agg = settleAgg(F.daily, F.naver, F.coupang, 2026);
var k = settleKpi(agg);
OUT.kpi = k;

/* 2) 월별 시계열 — 자료 없음 / 적자 / 최고 매출월 / 최저 순이익월 / 전월 */
var ms = settleMonthSeries(agg);
OUT.has = ms.months.map(function(m){ return m.has; });
OUT.net = ms.months.map(function(m){ return m.net; });
OUT.latest = ms.latest; OUT.prev = ms.prev;
OUT.best = ms.bestSales ? [ms.bestSales.m, ms.bestSales.sales] : null;
OUT.worst = ms.worstNet ? [ms.worstNet.m, ms.worstNet.net] : null;
OUT.max = ms.max;
OUT.rates = ms.months.map(function(m){ return m.rate; });
OUT.summary = settleMonthSummary(agg);

/* 3) 지출 대분류 11개 — ② 만 수수료 2항목 제외, 합계 = 총지출 */
var ct = settleCatTotals(agg.matrix);
OUT.cats = ct.cats; OUT.catSum = ct.sum; OUT.catExcluded = ct.excluded;
OUT.expense = agg.totals.expense;
OUT.catCount = ct.cats.length;

/* 4) 권한 — 승인 참여자 입력, 삭제는 대장 또는 본인 줄만 */
state.isOwner = false; state.isApproved = false; state.user = null;
OUT.editNone = settleCanEdit();
OUT.formNone = settleFormDaily() + settleFormNaver() + settleFormCoupang() + settleFormWittak();
state.isApproved = true; state.user = { uid: 'u1' };
OUT.editMember = settleCanEdit();
var fd = settleFormDaily(), fn = settleFormNaver(), fc = settleFormCoupang(), fw = settleFormWittak();
OUT.forms = [fd.indexOf('data-st="daily"') >= 0, fn.indexOf('data-st="naver"') >= 0,
             fc.indexOf('data-st="coupang"') >= 0, fw.indexOf('data-st="wittak"') >= 0];
OUT.formYear = [fd.indexOf('2026년으로 저장됩니다') >= 0, fn.indexOf('2026년으로 저장됩니다') >= 0,
                fc.indexOf('2026년으로 저장됩니다') >= 0, fw.indexOf('2026년으로 저장됩니다') >= 0];
OUT.formDate = /name="date" value="2026-/.test(fd);
state.isOwner = false; state.isApproved = true;
OUT.delOwnerOnly = [settleCanDelete({ byUid: 'u1' }), settleCanDelete({ byUid: 'u2' }),
                    settleCanDelete({ by: '원본 엑셀' })];
state.isOwner = true; state.user = { uid: 'owner' };
OUT.delOwner = [settleCanDelete({ byUid: 'u1' }), settleCanDelete({ by: '원본 엑셀' })];

/* 5) 저장 — byUid 기록, 권한 없으면 막힘 */
state.isOwner = false; state.isApproved = true; state.user = { uid: 'u1' };
db = makeDb();
function makeForm(kind, vals){
  return { getAttribute: function(){ return kind; },
    querySelector: function(sel){ var m = /name="([^"]+)"/.exec(sel), n = m ? m[1] : '';
      var v = vals[n]; return { value: (v === undefined ? '' : v) }; },
    reset: function(){} };
}
settleSaveForm(makeForm('daily', { date: '2026-05-10', item: '택배비(출고)', amt: '32,000', memo: '참여자 입력' }));
OUT.writeDaily = __writes.length ? __writes[__writes.length - 1].obj : null;
nexp = __toasts.length;
state.isApproved = false; state.user = null;
settleSaveForm(makeForm('daily', { date: '2026-05-10', item: '택배비(출고)', amt: '1' }));
OUT.blockedWrite = __writes.length;   /* 권한 없으면 늘지 않아야 한다 */
OUT.blockedToast = __toasts[__toasts.length - 1];

/* 6) 삭제 — 남의 줄은 막고 내 줄만 지운다 */
state.isApproved = true; state.user = { uid: 'u1' };
stData.daily = { a: { byUid: 'u1', by: '참여자' }, b: { byUid: 'u2', by: '다른 사람' }, c: { by: '원본 엑셀' } };
settleDelete('daily', 'b');
OUT.removeOther = __removes.slice();
settleDelete('daily', 'c');
OUT.removeNoUid = __removes.slice();
settleDelete('daily', 'a');
OUT.removeMine = __removes.slice();

/* 7) .xlsx — 종합 요약표 · 퍼센트 서식 */
var bytes = settleXlsxBytes({ year: 2026, daily: F.daily, naver: F.naver, coupang: F.coupang,
                              wittak: F.wittak, taxDone: {} });
OUT.xlsxB64 = settleB64(bytes);
var sheet = settleWorkbookSheets({ year: 2026, daily: F.daily, naver: F.naver, coupang: F.coupang,
                                   wittak: F.wittak, taxDone: {} })[0];
OUT.sheetRows = sheet.rows.length;
OUT.kpiRow = sheet.rows.filter(function(r){ return r && r[0] === '순이익률'; })[0];
OUT.totalRow = sheet.rows.filter(function(r){ return r && r[0] === '총매출'; })[0];
OUT.catRows = sheet.rows.filter(function(r){ return r && typeof r[0] === 'string' && '①②③④⑤⑥⑦⑧⑨⑩⑪'.indexOf(r[0].charAt(0)) >= 0; }).length;
OUT.rateRow = sheet.rows.filter(function(r){ return r && (r[0] === '월별 순이익률(매출 기준)' || (r[0] && r[0].s === '월별 순이익률(매출 기준)')); })[0];

JSON.stringify(OUT);
"""


def run() -> dict:
    ctx = quickjs.Context()
    ctx.eval(PRELUDE + "\n" + settle_block() + "\n" + settle_screen())
    return json.loads(ctx.eval(PROGRAM % {"fixtures": json.dumps(FIXTURES, ensure_ascii=False)}))


_N = [0]


def check(label, got, want):
    if got != want:
        raise AssertionError("%s: got %r, want %r" % (label, got, want))
    _N[0] += 1
    print("  ✓ %s" % label)


def main() -> int:
    res = run()

    print("권한 — 승인 참여자 전원 입력")
    check("미승인은 입력 불가", res["editNone"], False)
    check("미승인이면 입력 폼 4종 모두 없음", res["formNone"], "")
    check("승인 참여자는 입력 가능", res["editMember"], True)
    check("승인 참여자에게 폼 4종 생성", res["forms"], [True, True, True, True])
    check("저장 연도 확인 문구 4종", res["formYear"], [True, True, True, True])
    check("날짜 기본값은 화면에서 고른 연도", res["formDate"], True)

    print("권한 — 삭제는 대장 또는 본인 줄만")
    check("참여자: 내 줄만 삭제 가능", res["delOwnerOnly"], [True, False, False])
    check("대장: 전부 삭제 가능(원본 엑셀 줄 포함)", res["delOwner"], [True, True])
    check("저장 시 byUid 기록", (res["writeDaily"]["byUid"], res["writeDaily"]["by"]), ("u1", "참여자"))
    check("저장 시 연도·월 기록", (res["writeDaily"]["y"], res["writeDaily"]["m"]), (2026, 5))
    check("권한 없으면 저장 안 됨", res["blockedWrite"], 1)
    check("권한 없을 때 안내 문구", res["blockedToast"], "권한이 없어 저장할 수 없어요(대장님께 요청)")
    check("남의 줄 삭제는 요청조차 안 감", res["removeOther"], [])
    check("byUid 없는 원본 줄도 참여자는 삭제 불가", res["removeNoUid"], [])
    check("내 줄 삭제 경로", res["removeMine"], ["office/settle/daily/a"])

    print("KPI 5종")
    k = res["kpi"]
    check("총매출 = 네이버+쿠팡", k["sales"], 1102000)
    check("총정산 = 네이버+쿠팡", k["settle"], 992000)
    check("총지출(수수료 2항목 제외)", k["expense"], 734000)
    check("순이익 = 총정산 − 총지출", k["net"], 258000)
    check("순이익률 = 순이익 / 총매출", round(k["rate"], 6), round(258000 / 1102000, 6))

    print("월별 시계열 — 자료 없음 · 적자")
    check("1~4월은 자료 없음", res["has"][:4], [False, False, False, False])
    check("5월 적자", res["net"][4] < 0, True)
    check("6월 흑자", res["net"][5] > 0, True)
    check("12월(지출만) 적자", res["net"][11] < 0, True)
    check("12월은 자료 있음", res["has"][11], True)
    check("최고 매출월 6월", res["best"], [6, 1050000])
    check("최저 순이익월 5월", res["worst"], [5, -573000])
    check("자료 있는 마지막 달 12월 · 전월 6월", (res["latest"], res["prev"]), (12, 6))
    check("자료 없는 달은 순이익률 없음(null)", res["rates"][:4], [None, None, None, None])
    check("월 요약에 최고 매출월·최저 순이익월·전월 대비", all(x in res["summary"] for x in
          ["최고 매출월 6월", "최저 순이익월 5월", "전월 대비 12월", "자료 없는 달은 비교에서 제외"]), True)

    print("지출 대분류 11개")
    check("대분류 11개", res["catCount"], 11)
    check("① 매입·원가", res["cats"][0]["total"], 700000)
    check("② 플랫폼·수수료는 수수료 2항목 제외", res["cats"][1]["total"], 0)
    check("③ 물류·배송", res["cats"][2]["total"], 30000)
    check("제외된 수수료 합", res["catExcluded"], 19000)
    check("11개 합계 = 총지출", res["catSum"], res["expense"])

    print(".xlsx 종합 요약표")
    _tv = res["totalRow"][1]
    check("총매출 행", _tv["v"] if isinstance(_tv, dict) else _tv, 1102000)   # v1.40: 금액 셀에 색 서식({v,st})이 붙는다
    check("순이익률 셀은 퍼센트 객체", isinstance(res["kpiRow"][1], dict) and "p" in res["kpiRow"][1], True)
    check("순이익률 값", round(res["kpiRow"][1]["p"], 6), round(258000 / 1102000, 6))
    check("대분류 11행", res["catRows"], 11)
    check("월별 순이익률 행 12칸", len(res["rateRow"]) - 1, 12)

    raw = base64.b64decode(res["xlsxB64"])
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
        f.write(raw)
        path = f.name
    import openpyxl
    wb = openpyxl.load_workbook(path, data_only=True)
    sm = wb["종합"]
    check("openpyxl 시트 8종 유지", len(wb.sheetnames), 8)
    rows = [[c.value for c in r] for r in sm.iter_rows()]
    labels = [r[0] for r in rows]
    check("요약 지표 블록 있음", "요약 지표" in labels, True)
    kpi_row = rows[labels.index("순이익률")]
    check("엑셀 순이익률 값", round(kpi_row[1], 6), round(258000 / 1102000, 6))
    check("엑셀 순이익률 서식 0.00%", sm.cell(labels.index("순이익률") + 1, 2).number_format, "0.00%")
    ratio_row = rows[labels.index("판매처") + 1]
    check("네이버 판매비율 서식 0.00%", sm.cell(labels.index("판매처") + 2, 4).number_format, "0.00%")
    check("판매비율 값 유지", round(ratio_row[3], 6), round(1052000 / 1102000, 6))
    check("총지출 행", rows[labels.index("총지출")][1], 734000)
    check("순이익 행", rows[labels.index("순이익")][1], 258000)
    check("대분류 합계 행", rows[labels.index("대분류 합계")][1], 734000)
    check("플랫폼 대분류 비고", "판매수수료 2항목 제외(정산에서 이미 차감)" in str(rows[labels.index("② 플랫폼·판매수수료")][2]), True)
    rate_idx = labels.index("월별 순이익률(매출 기준)")
    check("월별 순이익률 1월은 —", sm.cell(rate_idx + 1, 2).value, "—")
    check("월별 순이익률 5월(적자)", round(sm.cell(rate_idx + 1, 6).value, 6), round(-573000 / 52000, 6))
    check("월별 순이익률 5월 서식", sm.cell(rate_idx + 1, 6).number_format, "0.00%")
    print("\n모든 v1.37 단위 테스트 통과 (%d개)" % _N[0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
