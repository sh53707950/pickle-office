#!/usr/bin/env python3
"""v1.35 단위 테스트 — 정산 계산식 · .xlsx 생성 · 채팅 삭제/댓글 로직.

index.html 에서 함수를 그대로 잘라내 QuickJS 로 돌린다(DOM·Firebase 는 최소 스텁).
만들어진 .xlsx 바이트는 Python openpyxl 로 실제 파싱해 시트·헤더·값을 확인한다.

실행:  python3 tests/test_v135.py
"""
import base64
import json
import sys
import tempfile
from pathlib import Path

import quickjs

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "index.html").read_text(encoding="utf-8")

CHAT_FUNCS = [
    "poDirectForOther",
    "poPrevDropped",
    "poMsgPurge",
    "poBadgeRecheck",
    "poClearRoomCache",
    "startReply",
    "pushReplyTo",
    "poMirrorMsg",
]


def extract(name: str) -> str:
    start = HTML.index("function " + name + "(")
    brace = HTML.index("{", start)
    depth = 0
    for i in range(brace, len(HTML)):
        c = HTML[i]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return HTML[start : i + 1]
    raise SystemExit("unbalanced: " + name)


def settle_block() -> str:
    a = HTML.index("var SET_CATS = ")
    b = HTML.index("/* ---------------------------------------------------------------- 화면 */")
    return HTML[a:b]


FIXTURES = {
    "daily": [
        {"y": 2026, "m": 1, "date": "2026-01-05", "item": "택배비(출고)", "amt": 32000, "memo": "테스트"},
        {"y": 2026, "m": 1, "date": "2026-01-06", "item": "네이버 스마트스토어 판매수수료", "amt": 5000},
        {"y": 2026, "m": 2, "date": "2026-02-01", "item": "쿠팡 판매수수료", "amt": 3000},
        {"y": 2026, "m": 2, "date": "2026-02-02", "item": "사무용품·소모품비", "amt": 12000},
        {"y": 2025, "m": 1, "date": "2025-01-01", "item": "택배비(출고)", "amt": 9999},
    ],
    "naver": [
        {"y": 2026, "m": 1, "due": "2026.01.12", "done": "2026.01.12", "sales": 100000, "fee": 10000,
         "benefit": 0, "dailyDeduct": 0, "hold": 0, "wallet": 0, "returnCare": 0, "feeRefund": 0, "settle": None},
        {"y": 2026, "m": 2, "due": "2026.02.12", "done": "", "sales": 50000, "fee": 5000,
         "benefit": 0, "dailyDeduct": 0, "hold": 0, "wallet": 0, "returnCare": 0, "feeRefund": 0, "settle": 45000},
    ],
    "coupang": [
        {"y": 2026, "m": 1, "kind": "판매액", "sales": 60000, "fee": 6000, "coupon": 0},
        {"y": 2026, "m": 1, "kind": "배송료", "sales": 3000, "fee": 0, "coupon": 0},
        {"y": 2026, "m": 1, "kind": "합계", "sales": 63000, "fee": 6000, "coupon": 0, "final": 57000},
        {"y": 2026, "m": 2, "kind": "판매액", "sales": 20000, "fee": 2000, "coupon": 1000},
    ],
    "wittak": [
        {"y": 2026, "m": 3, "date": "2026-03-02", "product": "테스트 상품", "qty": 2, "cost": 10000,
         "supply": 12000, "vat": 1200, "paid": 13000, "shipping": 3000},
    ],
}

PRELUDE = r"""
var state = { isOwner: true, messages: {}, room: 'hall', view: 'chat' };
var _live = {}, _older = {}, hasMore = {}, _badgeNewest = {}, _lastMsgTs = {}, _lastReplyTs = {},
    newReplies = {}, openReplies = {}, _enterSeen = {}, _chatInited = {};
var replyTarget = null;
var __writes = [];
var firebase = { database: { ServerValue: { TIMESTAMP: '__TS__' } } };
var db = {
  ref: function(path){
    return {
      push: function(obj){
        var copy = JSON.parse(JSON.stringify(obj));
        __writes.push({ path: path, obj: copy });
        var p = { key: 'K' + (__writes.length) };
        return p;
      }
    };
  }
};
function listify(v){
  var out = [];
  if(!v) return out;
  if(Array.isArray(v)) return v.slice();
  if(typeof v === 'object'){
    Object.keys(v).forEach(function(k){
      var x = v[k];
      if(x && typeof x === 'object'){ if(!x.__key) x.__key = k; out.push(x); }
    });
  }
  return out;
}
function isMySid(sid){ return sid === 'me' || sid === 'sangho'; }
function $(sel){ return null; }
function toast(){}
function renderRoomPills(){}
function refreshNewBadges(){}
function renderReplyBanner(){}
function renderChat(){}
function setTimeout(){}
function clearTimeout(){}
"""

PROGRAM = r"""
var F = %(fixtures)s;
var OUT = {};

/* 1) 정산 계산식 */
var agg = settleAgg(F.daily, F.naver, F.coupang, 2026);
OUT.agg = {
  nSales: agg.totals.nSales, nFee: agg.totals.nFee, nSettle: agg.totals.nSettle,
  cSales: agg.totals.cSales, cFee: agg.totals.cFee, cSettle: agg.totals.cSettle,
  expense: agg.totals.expense, net: agg.totals.net,
  feeDeducted: agg.feeDeducted,
  totalAll: agg.matrix.total,
  month1: agg.months[0], month2: agg.months[1],
  ratioOnline: agg.ratio.naver + agg.ratio.coupang
};
OUT.coupangFeb = settleCoupangMonth(F.coupang, 2026, 2);
OUT.naverJan = settleNaverMonth(F.naver, 2026, 1);
OUT.wittak = settleWittakTotal(F.wittak, 2026);
OUT.num = [settleNum('1,234'), settleNum('-5'), settleNum(''), settleNum('12,000원')];

/* 2) .xlsx */
var bytes = settleXlsxBytes({ year: 2026, daily: F.daily, naver: F.naver, coupang: F.coupang,
                              wittak: F.wittak, taxDone: { 0: true } });
OUT.xlsxB64 = settleB64(bytes);
OUT.xlsxLen = bytes.length;
OUT.sheets = settleWorkbookSheets({ year: 2026, daily: F.daily, naver: F.naver, coupang: F.coupang,
                                    wittak: F.wittak, taxDone: {} }).map(function(s){ return s.name; });

/* 3) 채팅 — 삭제 판정 */
var prev = [{ __key: 'a', ts: 1 }, { __key: 'b', ts: 2 }, { __key: 'c', ts: 3 }];
OUT.cutOlder = poPrevDropped([{ __key: 'b', ts: 2 }, { __key: 'c', ts: 3 }, { __key: 'd', ts: 4 }], prev);
OUT.cutDeleted = poPrevDropped([{ __key: 'a', ts: 1 }, { __key: 'b', ts: 2 }], [{ __key: 'c', ts: 3 }]);
OUT.cutPushed = poPrevDropped([{ __key: 'd', ts: 4 }], prev);
OUT.cutEmpty = poPrevDropped([], prev);

/* 4) purge / 전체 삭제 */
state.messages = { hall: [{ __key: 'a', ts: 1 }, { __key: 'b', ts: 2 }] };
_live = { hall: [{ __key: 'a' }, { __key: 'b' }] };
_older = { hall: [{ __key: 'z' }] };
poMsgPurge('hall', 'a');
OUT.purge = { live: _live.hall.map(function(m){ return m.__key; }),
              older: _older.hall.map(function(m){ return m.__key; }),
              state: state.messages.hall.map(function(m){ return m.__key; }) };
poClearRoomCache('hall');
OUT.cleared = { live: _live.hall.length, older: _older.hall.length, state: state.messages.hall.length,
                badge: _badgeNewest.hall === undefined };

/* 5) 배지 재계산 */
state.messages = { hall: [{ __key: 'a', ts: 100, sid: 'other', replies: [{ __key: 'r', ts: 200, sid: 'other' }] },
                          { __key: 'b', ts: 300, sid: 'me' }] };
_badgeNewest = { hall: 999 };
poBadgeRecheck('hall');
OUT.badge = _badgeNewest.hall;
state.messages = { hall: [{ __key: 'b', ts: 300, sid: 'me' }] };
_badgeNewest = { hall: 999 };
poBadgeRecheck('hall');
OUT.badgeNone = _badgeNewest.hall === undefined;

/* 6) 댓글 — 원글 작성자에게만 */
var m = { __key: 'a', sid: 'orvia', name: '오르비아', text: '원글' };
startReply(m);
OUT.rt = { name: replyTarget.authorName, sid: replyTarget.authorSid };
pushReplyTo('a', { sid: 'me', name: '상호' }, '확인했습니다', null, null);
OUT.replyWrite = __writes[__writes.length - 1];
var mirror = poMirrorMsg({ sid: 'me', name: '상호' }, replyTarget, m, '원글', '확인했습니다', null, 'r1');
OUT.mirror = { text: mirror.text, to: mirror.to, toSid: mirror.toSid };
var m2 = { __key: 'b', sid: 'me', name: '상호', text: '내 글' };
startReply(m2);
OUT.rtSelf = { name: replyTarget.authorName, sid: replyTarget.authorSid };
var mirror2 = poMirrorMsg({ sid: 'orvia', name: '오르비아' }, replyTarget, m2, '내 글', '넵', null, 'r2');
OUT.mirrorSelf = { text: mirror2.text, to: mirror2.to, toSid: mirror2.toSid };
OUT.directForOther = poDirectForOther({ toSid: 'orvia' });

JSON.stringify(OUT);
"""


def run_js() -> dict:
    ctx = quickjs.Context()
    parts = [PRELUDE, settle_block()]
    parts += [extract(n) for n in CHAT_FUNCS]
    ctx.eval("\n".join(parts))
    prog = PROGRAM % {"fixtures": json.dumps(FIXTURES, ensure_ascii=False)}
    out = ctx.eval(prog)
    return json.loads(out)


_N = [0]


def check(label: str, got, want):
    if got != want:
        raise AssertionError("%s: got %r, want %r" % (label, got, want))
    _N[0] += 1
    print("  ✓ %s" % label)


def main() -> int:
    res = run_js()
    print("정산 계산식")
    a = res["agg"]
    check("네이버 매출", a["nSales"], 150000)
    check("네이버 수수료", a["nFee"], 15000)
    check("네이버 정산(자동 계산 포함)", a["nSettle"], 135000)
    check("쿠팡 매출(합계 줄 우선)", a["cSales"], 83000)
    check("쿠팡 수수료", a["cFee"], 8000)
    check("쿠팡 정산(예정)", a["cSettle"], 74000)
    check("46항목 합계(2026만)", a["totalAll"], 52000)
    check("수수료 2항목 합", a["feeDeducted"], 8000)
    check("지출 합계(2항목 제외)", a["expense"], 44000)
    check("순이익", a["net"], 165000)
    check("1월 지출(수수료 제외)", a["month1"]["expense"], 32000)
    check("1월 수익", a["month1"]["net"], 115000)
    check("2월 지출(수수료 제외)", a["month2"]["expense"], 12000)
    check("2월 수익", a["month2"]["net"], 50000)
    check("판매처 비율 합 1", round(a["ratioOnline"], 6), 1.0)
    check("2월 쿠팡(합계 줄 없음 → 판매액 합)", (res["coupangFeb"]["sales"], res["coupangFeb"]["settle"]), (20000, 17000))
    check("1월 네이버 정산 자동", res["naverJan"]["settle"], 90000)
    check("위탁 합계(매출 미합산)", (res["wittak"]["paid"], res["wittak"]["supply"]), (13000, 12000))
    check("숫자 파싱", res["num"], [1234, -5, 0, 12000])

    print(".xlsx 생성")
    check("시트 8종 이름", res["sheets"],
          ["종합", "일일상세입력", "네이버", "쿠팡", "위탁", "월별 지출 체크리스트", "비용항목 마스터", "연간 세무일정 체크리스트"])
    raw = base64.b64decode(res["xlsxB64"])
    check("ZIP 시그니처", raw[:4], b"PK\x03\x04")
    check("EOCD 시그니처", raw[-22:-18], b"PK\x05\x06")
    tmp = Path(tempfile.mkdtemp()) / "v135.xlsx"
    tmp.write_bytes(raw)
    import openpyxl
    wb = openpyxl.load_workbook(tmp, data_only=True)
    check("openpyxl 시트", wb.sheetnames, res["sheets"])
    ws = wb["종합"]
    check("종합 A1", ws["A1"].value, "2026년")
    check("종합 합계행 수익/지출", (ws["B3"].value, ws["C3"].value), (165000, 44000))
    check("종합 네이버 3열", (ws["D3"].value, ws["E3"].value, ws["F3"].value), (150000, 15000, 135000))
    check("종합 쿠팡 3열", (ws["G3"].value, ws["H3"].value, ws["I3"].value), (83000, 8000, 74000))
    check("종합 1월 수익", ws["B4"].value, 115000)
    check("종합 12월 수익", ws["B15"].value, 0)
    d = wb["일일상세입력"]
    check("일일 헤더", [d.cell(5, c).value for c in range(1, 6)],
          ["날짜", "항목(드롭다운 선택)", "대분류(자동)", "금액(원)", "비고"])
    check("일일 첫 줄 항목/대분류/금액", (d["B6"].value, d["C6"].value, d["D6"].value),
          ("택배비(출고)", "③ 물류·배송", 32000))
    check("일일 날짜 셀", d["A6"].value.strftime("%Y-%m-%d"), "2026-01-05")
    n = wb["네이버"]
    check("네이버 헤더 A/C", (n["A1"].value, n["C1"].value), ("2026년", "정산완료일"))
    check("네이버 합계행 정산", n["D2"].value, 135000)
    check("네이버 첫 줄 정산월", n["P3"].value, 1)
    cp = wb["쿠팡"]
    check("쿠팡 헤더 마지막", cp["O1"].value, "최종지급예정액(E-F)")
    ck = wb["월별 지출 체크리스트"]
    check("체크리스트 첫 항목", (ck["A5"].value, ck["B5"].value, ck["C5"].value, ck["O5"].value),
          ("① 매입·원가", "상품 매입비(사입비)", 0, 0))
    check("체크리스트 합계 행", (ck["A51"].value, ck["C51"].value, ck["O51"].value), ("합계", 37000, 52000))
    check("체크리스트 수수료제외 행", (ck["A52"].value, ck["C52"].value, ck["O52"].value),
          ("합계(플랫폼수수료제외)", 32000, 44000))
    mk = wb["비용항목 마스터"]
    check("마스터 헤더", [mk.cell(4, c).value for c in range(1, 8)],
          ["대분류", "지출 항목", "상세 내용", "비용(경비) 인정여부", "부가세 매입세액공제", "필요 증빙서류", "유의사항 / 절세 Tip"])
    check("마스터 46항목", mk["B50"].value, "벌금·과태료·가산세")
    tx = wb["연간 세무일정 체크리스트"]
    check("세무일정 헤더", [tx.cell(3, c).value for c in range(1, 5)], ["시기", "챙겨야 할 항목", "설명", "완료 체크"])
    check("세무일정 완료 체크", tx["D4"].value, "O")
    check("세무일정 마지막 줄", tx["A19"].value, "수시")
    wt = wb["위탁"]
    check("위탁 헤더", [wt.cell(1, c).value for c in range(1, 8)],
          ["월", "상품명", "상품주문옵션", "주문수량", "상품비", "공급가액", "부가세"])

    print("채팅 — 삭제")
    check("창 밖으로 밀린 글만 _older", [m["__key"] for m in res["cutOlder"]["older"]], ["a"])
    check("범위 안에서 사라진 글은 삭제", [m["__key"] for m in res["cutOlder"]["deleted"]], ["b", "c"])
    check("새 목록이 비면 전부 삭제", [m["__key"] for m in res["cutEmpty"]["deleted"]], ["a", "b", "c"])
    check("범위 안에서 지운 글만 삭제", [m["__key"] for m in res["cutDeleted"]["deleted"]], ["c"])
    check("새 글이 밀어낸 옛 글은 _older", [m["__key"] for m in res["cutPushed"]["older"]], ["a", "b", "c"])
    check("purge 세 캐시", res["purge"], {"live": ["b"], "older": ["z"], "state": ["b"]})
    check("전체 삭제 후 캐시·배지 비움", res["cleared"], {"live": 0, "older": 0, "state": 0, "badge": True})
    check("배지 재계산(남은 다른 사람 글)", res["badge"], 200)
    check("배지 재계산(내 글뿐 → 없음)", res["badgeNone"], True)

    print("채팅 — 댓글")
    check("startReply 작성자", res["rt"], {"name": "오르비아", "sid": "orvia"})
    check("pushReplyTo to/toSid", (res["replyWrite"]["obj"].get("to"), res["replyWrite"]["obj"].get("toSid")),
          ("오르비아", "orvia"))
    check("댓글 저장 경로", res["replyWrite"]["path"], "office/messages/hall/a/replies")
    check("미러 본문 @원글작성자", res["mirror"]["text"], "@오르비아 확인했습니다")
    check("미러 to/toSid", (res["mirror"]["to"], res["mirror"]["toSid"]), ("오르비아", "orvia"))
    check("내 글에 댓글이면 작성자=나", res["rtSelf"], {"name": "상호", "sid": "me"})
    check("내 글 미러 toSid=me", res["mirrorSelf"]["toSid"], "me")
    check("다른 사람에게 간 글 판정", res["directForOther"], True)
    print("\n모든 v1.35 단위 테스트 통과 (%d개)" % _N[0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
