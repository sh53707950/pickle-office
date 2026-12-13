#!/usr/bin/env python3
"""v1.33 채팅방 직접 검색 — 단위 테스트.

index.html 안의 실제 함수 본문을 그대로 잘라내 QuickJS로 실행한다(복사본이 아니라 원본 코드를 검사).
DOM·Firebase·렌더러는 최소 스텁으로 바꾼다.

실행:  python3 tests/test_search.py      (저장소 루트에서)
"""
import sys
from pathlib import Path

import quickjs

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "index.html").read_text(encoding="utf-8")

# 실제 코드를 그대로 가져와 실행할 함수들
REAL = [
    "listify",
    "msgFileArr",          # v1.34: msgFilesOf 가 부르는 첨부 추출
    "poReplyFilesByRef",   # v1.34: 미러 메시지의 댓글 첨부 복구
    "msgFilesOf",
    "isPresenceMsg",
    "poMsgEffTs",
    "poMsgByKey",
    "poMsgByTs",
    "poMsgList",
    "poMergeRoom",
    "poOlderAdd",
    "csActiveQ",
    "csHay",
    "csCollect",
    "csBarNav",
    "csMoreBtn",
    "csUpdateBar",
    "csReset",
    "csShow",
    "csRun",
    "csGo",
    "csMore",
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
var _PO_PRESENCE_PAT = /^$/;
var PO_FILE_URL_RE = /^https?:\/\//i;
var _live = {}, _older = {};
var MSG_OLDER_STEP = 31;
var searchOn = true, searchQuery = '';
var csHits = [], csIdx = -1, csCur = null, csLoading = false;
var csSavedScroll = null, csSavedRoom = null, csSeq = 0;
var _csTimer = null, jumpTarget = null, _jumpHold = 0, _jumpTimer = null, _chatRenderTimer = null;
var state = { room: 'hall', messages: { hall: [] } };
var hasMore = { hall: true };
var openReplies = {};
var __renders = 0, __toasts = [], __scrolled = [];
var __nodes = {}, __dom = {}, __marks = 0;   /* v1.34: __dom 은 document.getElementById 가 보는 실제 노드 표 */
var __els = {
  chatSearchCount: { textContent: '', className: '' },
  chatSearchPrev: { disabled: false },
  chatSearchNext: { disabled: false },
  chatSearchMore: { disabled: false, textContent: '', style: {} }
};
var document = { getElementById: function(id){ return __els[id] || __dom[id] || null; } };
var $ = function(sel){ return __els[String(sel).replace('#', '')] || null; };
function renderChat(){ __renders++; drawAll(); }   /* v1.34: 다시 그리면 노드도 새로 생긴다 */
function chatRenderFlush(){ __renders++; }
function chatRenderKeepPos(){ __renders++; }
function chatSetTop(){}
function toast(t){ __toasts.push(String(t)); }
function poFileUrl(){ return ''; }
function csNodeOf(cur){ return cur ? (__nodes[cur.key] || null) : null; }
function csScrollIntoView(node){ __scrolled.push(node); }
function csApplyCur(){ __marks++; }
function csApplyHighlights(){ __marks++; }
function csClearMarks(){}
function csScrollTo(){}

/* 가짜 RTDB — __pages 를 앞에서부터 한 장씩 돌려준다 */
var __pages = [], __dbCalls = 0;
var db = {
  ref: function(){
    return {
      orderByKey: function(){ return this; },
      endAt: function(){ return this; },
      limitToLast: function(){ return this; },
      once: function(){
        return {
          then: function(ok){
            __dbCalls++;
            var page = __pages.length ? __pages.shift() : null;
            var raw = {};
            (page || []).forEach(function(m){ raw[m.__key] = m; });
            ok({ val: function(){ return raw; } });
            return { catch: function(){} };
          },
          catch: function(){}
        };
      }
    };
  }
};
"""

TESTS = r"""
var __n = 0;
function ok(cond, label){
  __n++;
  if(!cond) throw new Error('FAIL #' + __n + ' ' + label);
}
function msg(key, ts, text, extra){
  var m = { __key: key, ts: ts, text: text, name: '오르비아룸', sid: 'orbia' };
  if(extra) for(var k in extra) m[k] = extra[k];
  return m;
}
function reply(key, ts, text){ return { __key: key, ts: ts, text: text, name: '뮤즈', sid: 'muse' }; }
function reset(){
  state.messages.hall = []; hasMore.hall = true;
  searchOn = true; searchQuery = '';
  csHits = []; csIdx = -1; csCur = null; csLoading = false; csSeq = 0;
  __pages = []; __dbCalls = 0; __toasts = []; __scrolled = []; __nodes = {}; __marks = 0; __renders = 0;
  _live = {}; _older = {}; openReplies = {};
  __els.chatSearchCount.textContent = ''; __els.chatSearchCount.className = '';
  __els.chatSearchPrev.disabled = false; __els.chatSearchNext.disabled = false;
  __els.chatSearchMore.disabled = false; __els.chatSearchMore.style = {};
}
function drawAll(){
  __nodes = {}; __dom = {};
  (state.messages.hall || []).forEach(function(m){
    __nodes[m.__key] = { id: 'msg-' + m.__key };
    __dom['msg-' + m.__key] = __nodes[m.__key];
    /* 실제 renderChat 과 같다 — 댓글은 펼친 말풍선만 그린다 */
    if(openReplies[m.__key] && m.replies){
      Object.keys(m.replies).forEach(function(k){
        __dom['rpl-' + m.__key + '-' + k] = { id: 'rpl-' + m.__key + '-' + k };
      });
    }
  });
}

/* 1. 말풍선 1개 = 1정거장 · 본문·댓글·파일명에서 찾는다 */
reset();
var list = [
  msg('a', 100, '일반 글'),
  msg('b', 200, '검색어 포함 글'),
  msg('c', 300, '다른 글', { files: [{ name: '검색어.png', type: 'image/png', data: 'x' }] }),
  msg('d', 400, '댓글 있는 글', { replies: { r1: reply('r1', 410, '댓글에 검색어'), r2: reply('r2', 420, '또 검색어') } }),
  msg('e', 500, '안내', { sys: true }),
  msg('f', 600, '검색어 포함 글'),
  { ts: 700, text: '검색어 키 없음' }
];
var hits = csCollect(list, '검색어');
ok(hits.length === 4, '1정거장 카운트(댓글 2개도 1건) ' + hits.length);
ok(hits[0].key === 'f' && hits[1].key === 'd' && hits[2].key === 'c' && hits[3].key === 'b', '최신 → 과거 순');
ok(hits[1].replyKey === 'r1', '댓글에서 찾으면 그 댓글로');
ok(hits[0].replyKey === null, '본문에서 찾으면 말풍선으로');

/* 2. 작성자 이름은 검색 대상이 아니다 (본문·댓글·파일명만) */
reset();
var named = [ msg('g', 100, '평범한 글', { name: '오르비아룸' }) ];
ok(csCollect(named, '오르비아룸').length === 0, '작성자 이름 제외');
ok(csCollect(named, '르비').length === 0, '작성자 일부 글자도 제외');
ok(csCollect([{ __key: 'h', ts: 1, text: 'A & B', name: 'x' }], 'a & b').length === 1, '엔티티 문자 그대로 매칭');

/* 3. csRun — 최신 매칭으로 이동하고, 자동으로 과거를 더 불러오지 않는다 */
reset();
state.messages.hall = [ msg('m1', 100, '검색어 하나'), msg('m2', 200, '검색어 둘'), msg('m3', 300, '무관') ];
drawAll();
hasMore.hall = true;
__pages = [[ msg('old1', 10, '옛 검색어') ]];   /* 불러올 페이지가 있어도 자동 조회 금지 */
csRun('검색어');
ok(__dbCalls === 0, '검색만으로 커서 조회하지 않음');
ok(csHits.length === 2, 'run hits');
ok(csIdx === 0 && csCur.key === 'm2', '가장 최근 매칭으로');
ok(__els.chatSearchCount.textContent === '1/2+', '카운터 ' + __els.chatSearchCount.textContent);
ok(__els.chatSearchPrev.disabled === false, '▲ 활성');
ok(__els.chatSearchNext.disabled === true, '진입 시 ▼ 비활성');
ok(__renders === 0, '타이핑만으로 다시 그리지 않음', __renders);

/* 3-b. v1.34: 댓글에만 있는 검색어 — 댓글이 접혀 있으면 펼쳐서 그 댓글로 간다 */
reset();
state.messages.hall = [ msg('r0', 100, '무관한 본문', { replies: { k1: reply('k1', 110, '댓글에만 검색어') } }) ];
drawAll();
ok(!document.getElementById('rpl-r0-k1'), '댓글은 접혀 있어 노드가 없다');
csRun('검색어');
ok(__renders === 1, '댓글 노드가 없어 한 번 다시 그린다', __renders);
ok(csCur && csCur.replyKey === 'k1', '매칭은 그 댓글');
ok(openReplies['r0'] === true, '그 댓글을 펼친다');
ok(!!document.getElementById('rpl-r0-k1'), '다시 그린 뒤 댓글 노드가 생겼다');
ok(__marks >= 1, '그 댓글에 강조·이동 표시');
var _r2 = __renders;
csGo(-1);
ok(__renders === _r2, '이미 있는 댓글로 옮길 때는 다시 그리지 않는다', __renders);

/* 4. ▲ 더 이전 / ▼ 더 최근 / 양 끝에서 멈춘다 */
reset();
state.messages.hall = [ msg('m1', 100, '검색어 하나'), msg('m2', 200, '검색어 둘'), msg('m3', 300, '검색어 셋') ];
drawAll();
csRun('검색어');
ok(csIdx === 0 && csCur.key === 'm3', 'start newest');
csGo(1); ok(csIdx === 1 && csCur.key === 'm2', '▲ 더 이전');
ok(__els.chatSearchCount.textContent === '2/3+', '카운터 ' + __els.chatSearchCount.textContent);
ok(__els.chatSearchNext.disabled === false, '▼ 활성');
csGo(1); ok(csIdx === 2 && csCur.key === 'm1', '▲ 마지막');
ok(__els.chatSearchPrev.disabled === true, '로드 범위 끝에서 ▲ 비활성(자동 조회 없음)');
ok(__dbCalls === 0, '끝에서도 자동 조회 없음');
csGo(1); ok(csIdx === 2, '끝에서는 움직이지 않음');
csGo(-1); ok(csIdx === 1, '▼ 더 최근');
csGo(-1); ok(csIdx === 0, '▼ 최신');
var before = __scrolled.length;
csGo(-1);
ok(__scrolled.length === before, '최신에서 더 안 내려감');

/* 5. [이전 글 더 찾기] — 한 번에 한 페이지만, 사용자가 누를 때만 */
reset();
state.messages.hall = [ msg('p0', 250, '무관'), msg('p2', 200, '최근 검색어') ];
drawAll();
hasMore.hall = true;
__pages = [[ msg('p2', 200, '최근 검색어'), msg('q1', 50, '무관'), msg('q2', 10, '옛 검색어') ]];
csRun('검색어');
ok(csIdx === 0 && csCur.key === 'p2', 'found in loaded');
csMore();
drawAll();
ok(__dbCalls === 1, '한 번 누르면 한 페이지');
ok(csCur.key === 'q2', '옛 페이지 매칭으로 이동');
ok(__els.chatSearchCount.textContent === '2/2', '카운터 ' + __els.chatSearchCount.textContent);
ok(__els.chatSearchMore.style.display === 'none', '더 없으면 버튼 숨김');
csMore();
ok(__dbCalls === 1, 'hasMore=false 면 조회하지 않음');

/* 6. 페이지에 결과가 없으면 안내하고 버튼은 남는다 */
reset();
state.messages.hall = [ msg('s1', 100, '검색어') ];
drawAll();
hasMore.hall = true;
__pages = [ (function(){ var a = []; for(var i = 0; i < 31; i++) a.push(msg('x' + i, 50 - i, '무관 ' + i)); return a; })() ];
csRun('검색어');
csMore();
ok(__dbCalls === 1, '한 페이지 조회');
ok(csHits.length === 1 && csIdx === 0, '기존 결과 유지');
ok(__toasts[__toasts.length - 1].indexOf('이 페이지에는 검색 결과가 없어요') !== -1, '안내 ' + __toasts[__toasts.length - 1]);
ok(__els.chatSearchMore.style.display !== 'none', '더 있을 수 있으면 버튼 유지');

/* 7. 0건 */
reset();
state.messages.hall = [ msg('z1', 100, '무관') ];
drawAll();
hasMore.hall = false;
csRun('없는검색어');
ok(csHits.length === 0, 'no hits');
ok(__els.chatSearchCount.textContent === '검색 결과 없음', '0건 안내 ' + __els.chatSearchCount.textContent);
ok(__els.chatSearchPrev.disabled === true && __els.chatSearchNext.disabled === true, '0건이면 ▲▼ 비활성');
ok(__els.chatSearchMore.style.display === 'none', '더 없으면 [더 찾기] 숨김');

/* 8. 찾는 중 표시 + 중복 요청 방지 */
reset();
state.messages.hall = [ msg('w1', 100, '무관') ];
drawAll();
searchQuery = '무관'; searchOn = true; csLoading = true; csIdx = 0;
csUpdateBar();
ok(__els.chatSearchCount.textContent === '찾는 중…', 'loading label');
ok(__els.chatSearchMore.disabled === true, '찾는 중에는 버튼 잠금');
var calls = __dbCalls;
csMore();
ok(__dbCalls === calls, '중복 요청 방지');

/* 9. 검색어 변경·종료 시 상태 초기화 */
reset();
state.messages.hall = [ msg('c1', 100, '검색어') ];
drawAll();
csRun('검색어');
ok(csCur && csCur.key === 'c1', '강조 대상 있음');
searchOn = false; searchQuery = '';
csReset();
ok(csHits.length === 0 && csIdx === -1 && csCur === null, 'reset state');
ok(__els.chatSearchCount.textContent === '', '카운터 비움');

/* 10. + 는 더 불러올 이전 글이 남았을 때만 */
reset();
state.messages.hall = [ msg('h1', 100, '검색어') ];
drawAll();
hasMore.hall = false;
csRun('검색어');
ok(__els.chatSearchCount.textContent === '1/1', 'plus 없음 ' + __els.chatSearchCount.textContent);
ok(__els.chatSearchMore.style.display === 'none', '더 찾기 버튼 숨김');
hasMore.hall = true;
csUpdateBar();
ok(__els.chatSearchCount.textContent === '1/1+', 'plus 표시 ' + __els.chatSearchCount.textContent);
ok(__els.chatSearchMore.style.display !== 'none', '더 찾기 버튼 표시');

/* 11. 검색어가 비면 강조를 지운다 */
reset();
state.messages.hall = [ msg('n1', 100, '검색어') ];
drawAll();
csRun('검색어');
csRun('   ');
ok(csHits.length === 0 && csCur === null && searchQuery === '', 'blank resets');

__n;
"""


def build_source() -> str:
    return (
        PRELUDE
        + "\n"
        + "\n\n".join(extract(n) for n in REAL)
        + "\n"
        + TESTS
    )


def main() -> int:
    src = build_source()
    ctx = quickjs.Context()
    try:
        ctx.eval(src)
    except Exception as e:  # noqa: BLE001
        print("FAIL:", e)
        return 1
    print("OK — v1.33 채팅 검색 단위 테스트 통과")
    return 0


if __name__ == "__main__":
    sys.exit(main())
