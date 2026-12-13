#!/usr/bin/env python3
"""체크리스트(선택 항목) 판정 — 단위 테스트.

index.html 의 실제 소스(PO_SEL_CTX … poChoiceItems)를 그대로 잘라 QuickJS 로 실행한다.
v1.32 에서 만든 20건 + v1.34 에서 고친 오탐 2건을 함께 본다.

실행:  python3 tests/test_choice_context.py      (저장소 루트에서)
"""
import json
import sys
from pathlib import Path

import quickjs

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "index.html").read_text(encoding="utf-8")

CASES = [
    # (설명, 메시지, 기대 항목 수, 기대 첫 항목 텍스트 일부)
    # ---- v1.32 기준 (그대로 유지되어야 한다) ----
    ("도입에서 골라 달라고 함", {"text": "아래 3개 중 마음에 드는 것을 골라 주세요.\n1. 빨강\n2. 파랑\n3. 검정"}, 3, "빨강"),
    ("목록 뒤 같은 문단에서 요청", {"text": "1. 지금 바로\n2. 내일 아침\n골라 주세요."}, 2, "지금 바로"),
    ("목록 뒤 빈 줄 건너 요청", {"text": "1. A안\n2. B안\n\n어느 쪽으로 할까요?"}, 2, "A안"),
    ("한 줄에 붙은 선택지 + 도입 요청", {"text": "어떤 방식으로 할까요? 1. 비로그인 2. 회원제"}, 2, "비로그인"),
    ("진행 여부를 알려 달라", {"text": "진행 여부를 알려 주세요.\n1. 진행\n2. 보류"}, 2, "진행"),
    ("어떻게 할지 물음", {"text": "다음 진행은 어떻게 할까요?\n1. 오늘은 여기까지\n2. 추가 진행"}, 2, "오늘은"),
    ("확정 부탁 + 원문자 목록", {"text": "■ 대장님 확정 부탁 (2건)\n① 안 A 로 할까요, 안 B 로 할까요?\n② 대장님이 받으실까요, 담당께 요청할까요?"}, 2, "안 A"),
    ("결정 필요 + 번호 목록", {"text": "■ 대장님 결정 필요\n1. 09:00 시작\n2. 15:00 시작"}, 2, "09:00"),
    ("구조화 choices", {"text": "확인해 주세요.", "choices": ["가", "나", "다"]}, 3, "가"),
    ("구조화 checklist", {"text": "확인해 주세요.", "checklist": {"0": "첫째", "1": "둘째"}}, 2, "첫째"),
    ("[ ] 체크박스는 보고 글에서도", {"text": "✅ 배포 완료 보고\n[ ] 링크 확인\n[ ] 기기 확인"}, 2, "링크 확인"),
    ("보고 글 숫자 목록 (오탐)", {"text": "✅ [이루비아] v1.31 웹 배포 완료 (2026-12-14)\n\n■ 구현\n1. 최근 30건만 구독\n2. 더보기 커서 조회\n3. 배지 감시"}, 0, ""),
    ("보고 뒤 절에서 '정해 주시면' (오탐)", {"text": "📋 [의견 종합] 출시 준비\n1. 출시 절차\n2. 독립 앱 분리\n3. 구조 결정\n4. 심사 문서\n\n**다음 단계**: 대장님이 어떤 방식을 원하시는지 정해 주시면 잡겠습니다."}, 0, ""),
    ("규칙 설명 인용 (오탐)", {"text": "규칙: 체크리스트는 '진행 여부' 질문 또는 선택 요청(진행할까요·골라 주세요)일 때만 표시합니다.\n1. 첫째 항목\n2. 둘째 항목"}, 0, ""),
    ("진행 여부 명사만 (오탐)", {"text": "진행 여부는 아래와 같습니다.\n1. A 완료\n2. B 완료"}, 0, ""),
    ("일반 의문문 되나요 (오탐)", {"text": "로그인이 되나요?\n1. 네\n2. 아니요"}, 0, ""),
    ("일반 의문문 인가요 (오탐)", {"text": "이게 맞는 가격 인가요?\n1. 맞음\n2. 아님"}, 0, ""),
    ("일반 의문문 일까요 (오탐)", {"text": "내일이 마감일까요?\n1. 내일\n2. 모레"}, 0, ""),
    ("요청 없는 번호 목록 (오탐)", {"text": "확인했습니다.\n1. 첫째\n2. 둘째"}, 0, ""),
    ("보고 제목 + 실제 선택 요청 (정상)", {"text": "🎁 무료응모 회차 결과입니다.\n· 5건 제출 완료\n\n다음 진행은 어떻게 할까요?\n1. 오늘은 여기까지\n2. 추가 진행"}, 2, "오늘은"),
    # ---- v1.34 (오르비아룸 검수 -P8lQ_7gKkLoUWke3hew) ----
    # 첫 줄 어딘가에 「완료」가 있다고 보고 글로 보면, 진짜 선택 질문이 통째로 걸러졌다.
    ("첫 줄에 「완료」가 있어도 선택 질문이면 항목화", {"text": "검수 완료 후 다음 작업을 골라 주세요.\n1. 댓글 첨부 수정\n2. 체크리스트 보완"}, 2, "댓글 첨부 수정"),
    ("첫 줄에 「완료」·버전이 있어도 선택 질문이면 항목화", {"text": "v1.33 검색 기능 완료 후 어느 쪽으로 할까요?\n1. 바로 배포\n2. 내일 배포"}, 2, "바로 배포"),
    # 보고 목록의 뒤 문장을 읽을 때 다음 목록의 요청 문구까지 끌어오면 보고 목록이 항목화됐다.
    ("보고 목록 뒤 다른 목록의 요청은 붙이지 않는다 (오탐)", {
        "text": "✅ v1.33 배포 완료\n1. 구현\n2. 테스트\n\n1. A안\n2. B안 — 어느 쪽으로 할까요"}, 0, ""),
    # 보고 글의 제목 표기는 여전히 보고 글
    ("「배포 완료 보고」 제목은 보고 글", {"text": "배포 완료 보고\n1. 구현 내용\n2. 테스트 결과"}, 0, ""),
    ("「✅ …배포 완료」 제목은 보고 글", {"text": "✅ 총괄비서실 v1.33 배포 완료\n\n1. 검색 추가\n2. 캐시 갱신"}, 0, ""),
]

JS = """
function listify(o){ if(!o || typeof o!=='object') return [];
  return Object.keys(o).filter(function(k){return !isNaN(+k);}).sort(function(a,b){return +a-+b;}).map(function(k){return o[k];}); }
__SRC__
var OUT = CASES.map(function(c){ var it = poChoiceItems(c.m);
  return {n: it?it.length:0, items: it||[]}; });
JSON.stringify(OUT);
"""


def main() -> int:
    start = HTML.index("var PO_SEL_CTX")
    end = HTML.index("var _poChkSel = {}", start)
    src = HTML[start:end]
    js = JS.replace("__SRC__", src)

    ctx = quickjs.Context()
    ctx.eval("var CASES = " + json.dumps([{"m": m} for _, m, _, _ in CASES], ensure_ascii=False) + ";")
    res = json.loads(ctx.eval(js))

    ok = 0
    for (desc, m, n, first), r in zip(CASES, res):
        good = r["n"] == n and (not first or (r["items"] and first in r["items"][0]["text"]))
        ok += 1 if good else 0
        print(("[PASS] " if good else "[FAIL] ") + desc + f" (기대 {n}개, 실제 {r['n']}개)")
    print()
    print(f"{ok}/{len(CASES)} 통과")
    return 0 if ok == len(CASES) else 1


if __name__ == "__main__":
    sys.exit(main())
