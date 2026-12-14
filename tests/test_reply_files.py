#!/usr/bin/env python3
"""v1.34 댓글 첨부 → 채팅방 미러 메시지 — 단위 테스트.

index.html 안의 실제 함수 본문을 그대로 잘라내 QuickJS로 실행한다(복사본이 아니라 원본 코드를 검사).
Firebase RTDB 는 push 만 받아 적는 스텁으로 바꾼다.

실행:  python3 tests/test_reply_files.py      (저장소 루트에서)
"""
import json
import sys
from pathlib import Path

import quickjs

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "index.html").read_text(encoding="utf-8")

REAL = [
    "listify",
    "msgFileArr",
    "poReplyFilesByRef",
    "msgFilesOf",
    "poMirrorChunks",
    "poMirrorMsg",
    "postReplyLatest",
]


def extract(name: str) -> str:
    """최상위 function NAME(...){ ... } 본문을 그대로 잘라낸다 (중괄호 짝 맞추기)."""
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


PRELUDE = r"""
var PO_FILE_URL_RE = /^https:\/\//i;
var PO_MIRROR_FILE_MAX = 11 * 1024 * 1024;
var __pushes = [];
var __failNext = 0;
var firebase = { database: { ServerValue: { TIMESTAMP: '__TS__' } } };
var db = {
  ref: function(path){
    return { push: function(obj){
      if(__failNext > 0){ __failNext--; return Promise.reject(new Error('blocked')); }
      var copy = JSON.parse(JSON.stringify(obj));
      copy.__path = path;
      __pushes.push(copy);
      return Promise.resolve({ key: 'k' + __pushes.length, path: path });
    } };
  }
};
var state = { room: 'ai_room', messages: { ai_room: [] } };
var __results = [], __errors = [];
function ok(cond, label, extra){
  __results.push((cond ? 'PASS ' : 'FAIL ') + label + (extra != null ? (' [' + extra + ']') : ''));
  if(!cond) __errors.push(label);
}
function reset(){ __pushes = []; __failNext = 0; state.messages.ai_room = []; }
function img(n, size){ return { name: n, type: 'image/png', data: 'data:image/png;base64,' + 'A'.repeat(size || 64) }; }
function doc(n){ return { name: n, type: 'application/pdf', data: 'data:application/pdf;base64,' + 'B'.repeat(64) }; }
var base = { sid: 'me', name: '대장', emoji: '👑', role: '사용자 닉네임', color: '#A9613A' };
var __chain = Promise.resolve();
function step(fn){ __chain = __chain.then(fn); return __chain; }
"""


TESTS = r"""
/* ---------- 1. 글 + 사진 한 장 (대장이 12-14 06:57 에 겪은 그 경우) ---------- */
var __p = step(function(){
  reset();
  state.messages.ai_room = [
    { __key: 'M1', name: '이루비아', text: '메뉴 폰트 컬러 검수 요청', ts: 1,
      replies: { R1: { __key: 'R1', name: '대장', text: '이 색으로 바꿔 주세요', ts: 2, files: [img('4156.png', 128)] } } }
  ];
  return postReplyLatest({ key: 'M1', name: '이루비아' }, base, '이 색으로 바꿔 주세요', [img('4156.png', 128)], 'R1');
}).then(function(){
  var m = __pushes[0] || {};
  ok(__pushes.length === 1, '글+사진 댓글 → 미러 1건', __pushes.length);
  ok(m.__path === 'office/messages/ai_room', '미러는 지금 방에 올라간다', m.__path);
  ok(Array.isArray(m.files) && m.files.length === 1 && m.files[0].name === '4156.png', '미러에 댓글 사진이 함께 실린다', JSON.stringify((m.files || []).map(function(f){ return f && f.name; })));
  ok(m.text === '@이루비아 이 색으로 바꿔 주세요', '미러 본문은 @원글작성자 + 댓글 글 (v1.35)', m.text);
  ok(m.replyTo && m.replyTo.key === 'M1' && m.replyTo.replyKey === 'R1', '원글·댓글 연결 유지', JSON.stringify(m.replyTo));
  ok(m.replyTo && m.replyTo.text === '메뉴 폰트 컬러 검수 요청', '원글 미리보기 유지', m.replyTo && m.replyTo.text);
});

/* ---------- 2. 사진만 (글 없음) ---------- */
__p = step(function(){ reset(); return postReplyLatest({ key: 'M1', name: '이루비아' }, base, '', [img('shot.png', 256)], 'R2'); }).then(function(){
  var m = __pushes[0] || {};
  ok(__pushes.length === 1 && m.files && m.files.length === 1, '사진만 보낸 댓글도 미러에 사진', __pushes.length);
  ok(m.text === '', '사진만이면 「📎 파일 1개」 대신 본문 비움(사진만 보임)', JSON.stringify(m.text));
});

/* ---------- 3. 파일(문서) 한 개 ---------- */
__p = step(function(){ reset(); return postReplyLatest({ key: 'M1', name: '이루비아' }, base, '확인 부탁', [doc('검수.pdf')], 'R3'); }).then(function(){
  var m = __pushes[0] || {};
  ok(m.files && m.files[0].name === '검수.pdf' && m.files[0].type === 'application/pdf', '문서 첨부도 미러에 실린다', m.files && m.files[0] && m.files[0].name);
});

/* ---------- 4. 첨부 없는 댓글 (기존 동작 유지) ---------- */
__p = step(function(){ reset(); return postReplyLatest({ key: 'M1', name: '이루비아' }, base, '글만', null, 'R4'); }).then(function(){
  var m = __pushes[0] || {};
  ok(__pushes.length === 1 && m.text === '@이루비아 글만' && m.files === undefined, '첨부 없는 댓글도 @원글작성자 접두어');
});

/* ---------- 5. 예전 호출 방식(개수) 호환 ---------- */
__p = step(function(){ reset(); return postReplyLatest({ key: 'M1', name: '이루비아' }, base, '', 2, 'R5'); }).then(function(){
  var m = __pushes[0] || {};
  ok(m.text === '📎 파일 2개' && m.files === undefined, '개수만 넘기던 옛 호출도 그대로 동작', JSON.stringify(m.text));
});

/* ---------- 6. 원글에 글이 없으면 첨부 이름을 미리보기로 / 서버 시각 ---------- */
__p = step(function(){
  reset();
  state.messages.ai_room = [ { __key: 'M1', name: '비서', text: '', ts: 1, files: [img('parent.png', 16)] } ];
  return postReplyLatest({ key: 'M1', name: '비서' }, base, '', [img('a.png', 16)], 'R8');
}).then(function(){
  var m = __pushes[0] || {};
  ok(m.ts === '__TS__', '시각은 서버 시각(ServerValue)', m.ts);
  ok(m.replyTo && m.replyTo.text === '📎 parent.png', '원글에 글이 없으면 첨부 이름을 미리보기로', m.replyTo && m.replyTo.text);
});

/* ---------- 7. 옛 미러(files 없음)는 원 댓글 첨부로 복구 ---------- */
__p = step(function(){
  reset();
  state.messages.ai_room = [
    { __key: 'M1', name: '이루비아', text: '검수 요청', ts: 1,
      replies: { R1: { __key: 'R1', name: '대장', text: '사진', ts: 2, files: [img('4156.png', 128)] } } },
    { __key: 'M2', ts: 3, name: '대장', text: '사진',
      replyTo: { key: 'M1', name: '이루비아', text: '검수 요청', parent: '', replyKey: 'R1' } }
  ];
  var mirrorOld = state.messages.ai_room[1];
  var got = msgFilesOf(mirrorOld);
  ok(got.length === 1 && got[0].name === '4156.png', 'v1.33 미러(files 없음)도 원 댓글 첨부를 보여 준다', got.length);
  reset();
  state.messages.ai_room = [ mirrorOld ];
  ok(msgFilesOf(mirrorOld).length === 0, '원 댓글이 화면에 없으면 빈 목록(오류 없음)', msgFilesOf(mirrorOld).length);
  reset();
  state.messages.ai_room = [
    { __key: 'M1', name: '이루비아', text: 'p', ts: 1,
      replies: { R1: { __key: 'R1', text: 'r', ts: 2, files: [img('old.png', 32)] } } },
    { __key: 'M2', ts: 3, text: 'r', files: [img('new.png', 32)],
      replyTo: { key: 'M1', name: '이루비아', text: 'p', parent: '', replyKey: 'R1' } }
  ];
  var f = msgFilesOf(state.messages.ai_room[1]);
  ok(f.length === 1 && f[0].name === 'new.png', '미러 자신의 files 가 우선', f.length && f[0].name);
  ok(msgFilesOf(null).length === 0 && msgFilesOf({}).length === 0, 'null·빈 메시지에도 안전');
});

/* ---------- 8. 큰 첨부 여러 개 → 쓰기 한도에 맞춰 나눠 올림 ---------- */
var big1 = img('big1.png', 6 * 1024 * 1024), big2 = img('big2.png', 6 * 1024 * 1024);
__p = step(function(){
  var ch = poMirrorChunks([big1, big2]);
  ok(ch.length === 2, '6MB 두 장은 미러 2건으로 나뉜다', ch.length);
  ok(ch[0].length + ch[1].length === 2, '나눠도 빠지는 파일은 없다', ch[0].length + '+' + ch[1].length);
  reset();
  return postReplyLatest({ key: 'M1', name: '이루비아' }, base, '큰 사진 둘', [big1, big2], 'R6');
}).then(function(){
  var a = __pushes[0] || {}, b = __pushes[1] || {};
  ok(__pushes.length === 2, '큰 첨부 미러는 2건으로 올라간다', __pushes.length);
  ok(a.text === '@이루비아 큰 사진 둘' && b.text === '', '나눈 미러는 첫 건에만 본문(v1.35 접두어)', JSON.stringify(a.text) + ' / ' + JSON.stringify(b.text));
  ok(a.files && a.files.length === 1 && b.files && b.files.length === 1, '두 건 모두 첨부를 가진다');
});

/* ---------- 9. 미러 쓰기가 막혀도 댓글 전송은 실패하지 않는다 ---------- */
__p = step(function(){
  reset(); __failNext = 1;
  return postReplyLatest({ key: 'M1', name: '이루비아' }, base, '글', [img('x.png', 32)], 'R7');
}).then(function(){
  ok(true, '미러 쓰기 실패는 예외로 새어 나오지 않는다(댓글은 이미 저장됨)');
}, function(){
  ok(false, '미러 쓰기 실패는 예외로 새어 나오지 않는다(댓글은 이미 저장됨)');
});
"""


def pump(ctx, limit: int = 500) -> None:
    for _ in range(limit):
        if not ctx.execute_pending_job():
            break


def main() -> int:
    ctx = quickjs.Context()
    ctx.set_memory_limit(512 * 1024 * 1024)
    ctx.set_max_stack_size(4 * 1024 * 1024)
    body = "\n".join(extract(n) for n in REAL)
    script = PRELUDE + "\n" + body + "\n" + TESTS
    try:
        ctx.eval(script)
        pump(ctx)
        out = ctx.eval("JSON.stringify({ results: __results, errors: __errors })")
    except Exception as e:  # noqa: BLE001
        print("실행 실패:", e)
        return 1
    data = json.loads(out)
    for line in data["results"]:
        print(("  " if line.startswith("PASS") else "! ") + line)
    print()
    if data["errors"]:
        print(f"실패 {len(data['errors'])}건 / 전체 {len(data['results'])}건")
        return 1
    print(f"전체 {len(data['results'])}건 통과")
    return 0


if __name__ == "__main__":
    sys.exit(main())
