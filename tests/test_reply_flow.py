#!/usr/bin/env python3
"""v1.34 댓글 첨부 전송 흐름 — 단위 테스트 (doSend → 댓글 저장 → 채팅방 미러).

index.html 의 doSend / pushReplyTo / postReplyLatest 를 그대로 잘라내 QuickJS로 돌린다.
DOM·Firebase·FileReader 는 최소 스텁이다.

실행:  python3 tests/test_reply_flow.py      (저장소 루트에서)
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
    "pushReplyTo",
    "doSend",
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


PRELUDE = r"""
var PO_FILE_URL_RE = /^https:\/\//i;
var PO_MIRROR_FILE_MAX = 11 * 1024 * 1024;
var MAX_FILE_BYTES = 8 * 1024 * 1024;
var MAX_MSG_BYTES = 8 * 1024 * 1024;
var MAX_PENDING_BYTES = 32 * 1024 * 1024;
var __writes = [];      /* { path, obj } */
var firebase = { database: { ServerValue: { TIMESTAMP: '__TS__' } } };
var __seq = 0;
function __mkRef(path){
  return {
    push: function(obj){
      var copy = JSON.parse(JSON.stringify(obj));
      __writes.push({ path: path, obj: copy });
      var key = 'K' + (++__seq);
      var pr = Promise.resolve({ key: key });   /* firebase push() 는 Thenable + .key */
      pr.key = key;
      return pr;
    }
  };
}
var db = { ref: function(path){ return __mkRef(path); } };
var state = { room: 'ai_room', messages: { ai_room: [] } };
var __results = [], __errors = [], __toasts = [];
function ok(cond, label, extra){
  __results.push((cond ? 'PASS ' : 'FAIL ') + label + (extra != null ? (' [' + extra + ']') : ''));
  if(!cond) __errors.push(label);
}
function toast(t){ __toasts.push(String(t)); }
var pendingFiles = [], replyTarget = null, mentionTarget = '@all', _sending = false;
var __input = { value: '' };
function $(sel){ return String(sel).indexOf('msgInput') >= 0 ? __input : null; }
function autosizeMsg(){}
function renderPending(){}
function clearPending(){ pendingFiles = []; }
function scrollChat(){}
function cancelReply(){ replyTarget = null; }
function senderById(){ return { id: 'me', name: '대장', emoji: '👑', role: '사용자 닉네임', color: '#A9613A' }; }
function detectMentionTarget(){ return null; }
function readAsDataURL(file){
  /* 실제 FileReader 대신 파일 크기만큼의 base64 를 만든다 */
  var n = Math.ceil((file.size || 0) * 4 / 3);
  return Promise.resolve('data:' + (file.type || 'application/octet-stream') + ';base64,' + 'A'.repeat(n));
}
function mkPending(name, type, size){
  return { file: { name: name, type: type, size: size }, name: name, type: type, size: size, url: '' };
}
function reset(){ __writes = []; __toasts = []; pendingFiles = []; replyTarget = null; _sending = false; __input.value = ''; __seq = 0; pushReplyTo._lastKey = null; }
function replies(to){ return __writes.filter(function(w){ return w.path.indexOf('/replies') >= 0; }); }
function mirrors(){ return __writes.filter(function(w){ return w.path === 'office/messages/ai_room'; }); }
var __chain = Promise.resolve();
function step(fn){ __chain = __chain.then(fn); return __chain; }
function flush(n){ var p = Promise.resolve(); for(var i = 0; i < n; i++) p = p.then(function(){}); return p; }
"""


TESTS = r"""
/* ---------- 1. 댓글 모드에서 사진 1장 + 글 전송 ---------- */
var __p = step(function(){
  reset();
  state.messages.ai_room = [{ __key: 'M1', name: '이루비아', text: '메뉴 폰트 컬러 검수', ts: 1 }];
  replyTarget = { key: 'M1', name: '이루비아', text: '메뉴 폰트 컬러 검수', parent: null };
  __input.value = '이 색으로 바꿔 주세요';
  pendingFiles = [mkPending('4156.png', 'image/png', 120000)];
  doSend();
  return flush(40);
}).then(function(){
  var r = replies(), m = mirrors();
  ok(r.length === 1, '댓글로 1건 저장', r.length);
  ok(r[0] && r[0].path === 'office/messages/ai_room/M1/replies', '댓글 경로', r[0] && r[0].path);
  ok(r[0] && r[0].obj.files && r[0].obj.files.length === 1 && r[0].obj.files[0].name === '4156.png', '댓글에 사진 저장', r[0] && JSON.stringify((r[0].obj.files || []).map(function(f){ return f.name; })));
  ok(r[0] && r[0].obj.text === '이 색으로 바꿔 주세요', '댓글 본문', r[0] && r[0].obj.text);
  ok(m.length === 1, '채팅방 미러 1건', m.length);
  ok(m[0] && m[0].obj.files && m[0].obj.files.length === 1 && m[0].obj.files[0].name === '4156.png', '미러에도 사진이 실린다', m[0] && JSON.stringify((m[0].obj.files || []).map(function(f){ return f.name; })));
  ok(m[0] && m[0].obj.replyTo && m[0].obj.replyTo.replyKey === 'K1', '미러는 댓글 키를 가리킨다', m[0] && m[0].obj.replyTo && m[0].obj.replyTo.replyKey);
  ok(m[0] && m[0].obj.text === '@이루비아 이 색으로 바꿔 주세요', '미러 본문은 @원글작성자 + 댓글 글 (v1.35)', m[0] && m[0].obj.text);
  ok(pendingFiles.length === 0 && __input.value === '', '전송 뒤 입력창·대기 첨부 비움');
  ok(!_sending, '전송 상태 해제');
});

/* ---------- 2. 댓글 모드에서 사진만 (글 없음) ---------- */
__p = step(function(){
  reset();
  replyTarget = { key: 'M1', name: '이루비아', text: '검수', parent: null };
  pendingFiles = [mkPending('shot.png', 'image/png', 50000)];
  doSend();
  return flush(40);
}).then(function(){
  var r = replies(), m = mirrors();
  ok(r.length === 1 && r[0].obj.text === '' && r[0].obj.files.length === 1, '사진만 댓글 저장', r.length);
  ok(m.length === 1 && m[0].obj.text === '' && m[0].obj.files.length === 1, '사진만 미러도 사진만', m.length && JSON.stringify(m[0].obj.text));
});

/* ---------- 3. 댓글 모드에서 파일 2개(5MB+5MB) → 댓글 2건 + 미러 2건 ---------- */
__p = step(function(){
  reset();
  replyTarget = { key: 'M1', name: '이루비아', text: '검수', parent: { key: 'R1', name: '뮤즈' } };
  __input.value = '큰 사진 둘';
  pendingFiles = [mkPending('a.png', 'image/png', 5 * 1024 * 1024), mkPending('b.png', 'image/png', 5 * 1024 * 1024)];
  doSend();
  return flush(40);
}).then(function(){
  var r = replies(), m = mirrors();
  ok(r.length === 2, '8MB 한도를 넘으면 댓글을 나눠 저장', r.length);
  ok(r[0] && r[0].obj.text === '큰 사진 둘' && r[1] && r[1].obj.text === '', '나눈 댓글은 첫 건에만 본문', (r[0] || {}).obj && r[0].obj.text);
  ok(r[0] && r[0].obj.pid === 'R1' && r[0].obj.pname === '뮤즈', '대댓글 대상 유지(pid·pname)', r[0] && r[0].obj.pid);
  ok(m.length === 2, '미러도 16MB 쓰기 한도에 맞춰 2건', m.length);
  var names = [];
  m.forEach(function(w){ (w.obj.files || []).forEach(function(f){ names.push(f.name); }); });
  ok(names.length === 2 && names.indexOf('a.png') >= 0 && names.indexOf('b.png') >= 0, '나눠 올린 미러에 두 파일 모두', names.join(','));
});

/* ---------- 4. 미러 생성이 실패해도 댓글은 남고 전송 상태가 풀린다 ---------- */
__p = step(function(){
  reset();
  replyTarget = { key: 'M1', name: '이루비아', text: '검수', parent: null };
  __input.value = '글';
  var realRef = db.ref;
  db.ref = function(path){
    if(path === 'office/messages/ai_room') return { push: function(){ return Promise.reject(new Error('blocked')); } };
    return realRef(path);
  };
  doSend();
  var tick = Promise.resolve();
  return tick.then(function(){}).then(function(){}).then(function(){}).then(function(){}).then(function(){
    db.ref = realRef;
  });
}).then(function(){
  var r = replies();
  ok(r.length === 1, '미러가 막혀도 댓글은 저장됨', r.length);
  ok(!_sending, '실패 뒤에도 전송 상태가 풀린다', _sending);
});

/* ---------- 5. 댓글 모드가 아니면 예전처럼 새 메시지 1건 ---------- */
__p = step(function(){
  reset();
  __input.value = '일반 글';
  doSend();
  return flush(40);
}).then(function(){
  var m = mirrors();
  ok(m.length === 1 && !m[0].obj.replyTo, '일반 글은 새 메시지 1건(미러 아님)', m.length);
  ok(m[0] && m[0].obj.files === undefined, '일반 글에는 files 없음');
});
"""


def pump(ctx, limit: int = 800) -> None:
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
        for _ in range(20):   # setTimeout(30ms) 스텁을 여러 번 펌프
            pump(ctx)
    except Exception as e:  # noqa: BLE001
        print("실행 실패:", e)
        return 1
    # setTimeout 은 큐에만 쌓이므로 4번 케이스의 타이머를 직접 돌린다
    try:
        ctx.eval("(function(){ /* noop */ })()")
        pump(ctx)
        out = ctx.eval("JSON.stringify({ results: __results, errors: __errors, toasts: __toasts })")
    except Exception as e:  # noqa: BLE001
        print("결과 수집 실패:", e)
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
