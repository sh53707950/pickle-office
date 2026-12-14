#!/usr/bin/env python3
"""v1.36 단위 테스트 — 정산 계산식(혜택정산 차감) · .xlsx 내보내기(부호·수령자명·합계 줄) 검증.

index.html 에서 정산 함수를 그대로 잘라내 QuickJS 로 돌리고, 만들어진 .xlsx 를 openpyxl 로 실제 파싱한다.
실행:  python3 tests/test_v136.py
"""
import base64, json, sys, tempfile
from pathlib import Path
import quickjs
import openpyxl

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


def settle_block() -> str:
    a = HTML.index("var SET_CATS = ")
    b = HTML.index("/* ---------------------------------------------------------------- 화면 */")
    return HTML[a:b]


FIXTURES = {
    "daily": [
        {"y": 2026, "m": 6, "date": "2026-06-30", "item": "택배비(출고)", "amt": 26400},
        {"y": 2026, "m": 6, "date": "2026-06-30", "item": "네이버 스마트스토어 판매수수료", "amt": 13915},
        {"y": 2026, "m": 6, "date": "2026-06-30", "item": "쿠팡 판매수수료", "amt": 15618},
        {"y": 2026, "m": 9, "date": "2026-09-22", "item": "부자재·포장재비", "amt": 4000},
    ],
    # 정산금액을 비워 둔 줄 — 앱이 자동 계산해야 한다
    "naver": [
        {"y": 2026, "m": 6, "due": "2026.06.24", "done": "2026.06.24", "sales": 31000, "fee": 1964,
         "benefit": 500, "dailyDeduct": 0, "hold": 0, "wallet": 0, "returnCare": 0, "feeRefund": 0, "settle": None,
         "general": 28536, "fast": 0, "method": "계좌이체"},
        # 부호를 원본처럼 음수로 넣어도 같은 결과여야 한다
        {"y": 2026, "m": 9, "due": "2026.09.09", "done": "2026.09.09", "sales": 0, "fee": 0,
         "benefit": -400, "dailyDeduct": 0, "hold": 0, "wallet": 0, "returnCare": 0, "feeRefund": 0, "settle": None},
        {"y": 2026, "m": 11, "due": "2026.11.23", "done": "2026.11.23", "sales": 43320, "fee": 2140,
         "benefit": 300, "dailyDeduct": 0, "hold": 40880, "wallet": 0, "returnCare": 0, "feeRefund": 0, "settle": None},
        {"y": 2026, "m": 9, "due": "2026.09.30", "done": "2026.09.30", "sales": 0, "fee": 0,
         "benefit": 0, "dailyDeduct": 0, "hold": 0, "wallet": 0, "returnCare": 0, "feeRefund": 6337, "settle": None},
    ],
    "coupang": [
        {"y": 2026, "m": 6, "kind": "판매액", "period": "2026-06-01~2026-06-30", "sales": 180370, "fee": 20488,
         "vendorId": "A01706342", "vendor": "테스트몰", "settleType": "주정산", "final": 0},
        {"y": 2026, "m": 6, "kind": "배송료", "period": "2026-06-01~2026-06-30", "sales": 0, "fee": 0, "final": 0},
        {"y": 2026, "m": 6, "kind": "<합계>", "period": "2026-06-01~2026-06-30", "sales": 180370, "fee": 20488, "final": 159882},
        # 폼으로 넣은 줄 — 업체 정보가 비어 있어도 앞 줄 값을 이어 써야 한다
        {"y": 2026, "m": 7, "kind": "<합계>", "period": "2026-07-01~2026-07-31", "sales": 356000, "fee": 41604, "final": 314396},
    ],
    "wittak": [
        {"y": 2026, "m": 7, "date": "2026-07-13", "product": "테스트 상품", "option": "L", "qty": 2, "cost": 10800,
         "supply": 12547, "vat": 1253, "paid": 13800, "shipping": 3000, "orderedAt": "2026/07/13 14:50:27",
         "receiver": "홍길동"},
    ],
}

PROGRAM = r"""
var F = %(fixtures)s;
var OUT = {};
var agg = settleAgg(F.daily, F.naver, F.coupang, 2026);
OUT.totals = agg.totals;
OUT.ratio = agg.ratio;
OUT.month6 = agg.months[5];
OUT.auto = F.naver.map(function(r){ return settleNaverRow(r).auto; });
OUT.autoVsStored = F.naver.map(function(r){ var v = settleNaverRow(r); return [v.auto, v.settle]; });
OUT.signed = F.naver.map(function(r){ var s = settleNaverSigned(r); return [s.fee, s.benefit, s.ded, s.hold, s.wallet, s.care, s.refund, s.general]; });
var bytes = settleXlsxBytes({ year: 2026, daily: F.daily, naver: F.naver, coupang: F.coupang,
                              wittak: F.wittak, taxDone: {} });
OUT.xlsxB64 = settleB64(bytes);
JSON.stringify(OUT);
"""


def run():
    ctx = quickjs.Context()
    ctx.eval(settle_block())
    return json.loads(ctx.eval(PROGRAM % {"fixtures": json.dumps(FIXTURES, ensure_ascii=False)}))


_N = [0]


def check(label, got, want):
    if got != want:
        raise AssertionError("%s: got %r, want %r" % (label, got, want))
    _N[0] += 1
    print("  ✓ %s" % label)


def main():
    res = run()
    print("정산 계산식 — 혜택정산 차감")
    check("혜택 500 차감(31,000−1,964−500)", res["autoVsStored"][0], [28536, 28536])
    check("혜택 음수 입력도 차감(−400)", res["autoVsStored"][1], [-400, -400])
    check("보류 포함(43,320−2,140−300−40,880)", res["autoVsStored"][2], [0, 0])
    check("우대수수료환급은 더함(+6,337)", res["autoVsStored"][3], [6337, 6337])
    check("자동 = 저장 정산금액(전 줄)", [a == b for a, b in res["autoVsStored"]], [True, True, True, True])
    print("정산 계산식 — 집계는 그대로")
    t = res["totals"]
    check("네이버 매출", t["nSales"], 74320)
    check("네이버 정산", t["nSettle"], 34473)
    check("쿠팡 정산(<합계> 우선)", t["cSettle"], 474278)
    check("지출(수수료 2항목 제외)", t["expense"], 30400)
    check("수익", t["net"], 478351)

    print(".xlsx 내보내기")
    b = base64.b64decode(res["xlsxB64"])
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
        f.write(b)
        path = f.name
    wb = openpyxl.load_workbook(path, data_only=True)
    check("시트 8종", wb.sheetnames, ['종합', '일일상세입력', '네이버', '쿠팡', '위탁',
                                     '월별 지출 체크리스트', '비용항목 마스터', '연간 세무일정 체크리스트'])
    nv = wb["네이버"]
    hdr = [c.value for c in nv[1]]
    row = [c.value for c in nv[3]]
    check("네이버 수수료 음수 표기", row[hdr.index("수수료합계")], -1964)
    check("네이버 혜택정산 음수 표기", row[hdr.index("혜택정산")], -500)
    check("네이버 정산금액", row[hdr.index("정산금액")], 28536)
    check("네이버 일반정산금액", row[hdr.index("일반정산금액")], 28536)
    tot = [c.value for c in nv[2]]
    check("네이버 합계 수수료(음수 합)", tot[hdr.index("수수료합계")], -4104)
    check("네이버 합계 정산", tot[hdr.index("정산금액")], 34473)
    cp = wb["쿠팡"]
    chdr = [c.value for c in cp[1]]
    ctot = [c.value for c in cp[2]]
    check("쿠팡 합계 매출(이중 합산 없음)", ctot[chdr.index("매출금액(A)")], 536370)
    check("쿠팡 합계 정산", ctot[chdr.index("최종지급예정액(E-F)")], 474278)
    last = [c.value for c in cp[cp.max_row]]
    check("쿠팡 업체 정보 이어 쓰기(업체 ID)", last[chdr.index("업체 ID")], "A01706342")
    check("쿠팡 업체 정보 이어 쓰기(업체명)", last[chdr.index("업체명")], "테스트몰")
    wt = wb["위탁"]
    whdr = [c.value for c in wt[1]]
    wrow = [c.value for c in wt[3]]
    check("위탁 수령자명", wrow[whdr.index("수령자명")], "홍길동")
    check("위탁 주문일시", wrow[whdr.index("주문일시")], "2026/07/13 14:50:27")
    sm = wb["종합"]
    check("판매비율 4자리 유지(쿠팡)", round(sm.cell(19, 4).value, 4), round(536370 / 610690, 4))
    check("판매비율 4자리 유지(네이버)", round(sm.cell(18, 4).value, 4), round(74320 / 610690, 4))
    print("\n모든 v1.36 단위 테스트 통과 (%d개)" % _N[0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
