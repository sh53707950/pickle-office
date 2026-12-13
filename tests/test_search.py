#!/usr/bin/env python3
"""v1.33 채팅방 직접 검색 — 단위 테스트.

index.html 안의 실제 함수 본문을 그대로 잘라내 QuickJS로 실행한다(복사본이 아니라 원본 코드를 검사).
DOM·Firebase·렌더러는 최소 스텁으로 바꾼다.

실행:  python3 tests/test_search.py      (저장소 루트에서)
"""
import re
import sys
from pathlib import Path

import quickjs

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "index.html").read_text(encoding="utf-8")

# 스텁 대상이 아닌, 실제 코드를 그대로 가져와 실행할 함수들
REAL = [
    "listify",
    "msgFilesOf",
    "isPresenceMsg",
    "poMsgEffTs",
    "poMsgByKey",
    "poMsgByTs",
    "poMsgList",
    "poMergeRoom",
    "poOlderAdd",
    "csActiveQ",
    "csCollect",
    "csHas",
    "csBarNav",
    "csUpdateBar",
    "csClear",
    "csRestoreScroll",
    "csShow",
    "csRun",
    "csGo",
    "csLoadOlder",
]


def extract(name: str) -> str:
    """최상위 function NAME(...){ ... } 본문을 그대로 잘라낸다 (닫는 중괄호는 줄 맨 앞)."""
    start = HTML.index("function " + name + "(")
    end = HTML.index("\n}\n", start) + 3
    return HTML[start:end]


def build_source() -> str:
    prelude = r"""
/* ---------- 스텁 ---------- */
var _PO_PRESENCE_PAT = /^$/;
var PO_FILE_URL_RE = /^https?:\/\//i;
var _live = {}, _older = {};
var MSG_OLDER_STEP = 31, CS_AUTO_PAGES = 6;
var searchOn = true, searchQuery = '';
var csHits = [], csIdx = -1, csCur = null, csLoading = false, csDone = false;
var csSavedScroll = null, csSavedRoom = null, csSeq = 0, _csAutoPages = 0;
var jumpTarget = null, openReplies = {};
var state = { room: 'hall', messages: { hall: [] } };
var hasMore = { hall: true };
var __scrolled = [], __renders = 0, __toasts = [];
var __els = {
  chatSearchCount: { textContent: '', className: '' },
  chatSearchPrev: { disabled: false },
  chatSearchNext: { disabled: false }
};
var document = { getElementById: function(id){ return __els[id] || null; } };
var $ = function(sel){ return __els[String(sel).replace('#', '')] || null; };
var __box = { scrollTop: 0, clientHeight: 400, scrollHeight: 4000 };
var chatBox = { getBoundingClientRect: function(){ return { top: 0 }; } };
function renderChat(){ __renders++; }
function chatRenderKeepPos(){ __renders++; }
function chatSetTop(box, top){ __scrolled.push(top); }
function toast(t){ __toasts.push(String(t)); }
function poFileUrl(){ return ''; }
function __nodeOf(key){ return { getBoundingClientRect: function(){ return { top: 300, height: 40 }; } }; }
/* 화면에 그려진 글: renderChat 이 만든다고 가정하고 csShow 가 읽는 id 를 흉내낸다 */
var __drawn = {};
function __drawFromState(){
  __drawn = {};
  (state.messages[state.room] || []).forEach(function(m){
    __drawn['msg-' + m.__key] = __nodeOf(m.__key);
    listify(m.replies).forEach(function(rp){ if(rp.__key) __drawn['rpl-' + m.__key + '-' + rp.__key] = __nodeOf(rp.__key); });
  });
}
document.getElementById = function(id){
  if(__els[id]) return __els[id];
  if(!__drawn[id]) __drawFromState();
  return __drawn[id] || null;
};
/* 채팅 상자 스텁 — csScrollTo 가 쓰는 값 */
var __real$ = $;
function __boxEl(){ return { getBoundingClientRect: function(){ return { top: 0 }; },
  scrollTop: 0, clientHeight: 400 }; }

/* 가짜 RTDB — __pages 를 앞에서부터 한 장씩 돌려준다 (null 이면 더 없음) */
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
            __drawFromState();
            ok({ val: function(){ return raw; } });
            return { catch: function(){} };
          },
          catch: function(){}
        };
      }
    };
  }
};
/* csScrollTo 는 채팅 상자 DOM 을 읽으므로, 테스트에서는 이동 대상만 기록하고 같은 계산을 쓴다 */
var __scrollTargets = [];
function csScrollTo(node){ __scrollTargets.push(node); }
"""

    tests = r"""
/* ---------- 테스트 ---------- */
var __n = 0;
function ok(cond, label){
  __n++;
  if(!cond) throw new Error('FAIL #' + __n + ' ' + label);
}
function msg(key, ts, text, extra){
  var m = { __key: key, ts: ts, text: text, name: '비서', sid: 'orbia' };
  if(extra) for(var k in extra) m[k] = extra[k];
  return m;
}
function reply(key, ts, text){ return { __key: key, ts: ts, text: text, name: '뮤즈', sid: 'muse' }; }
function reset(){
  state.messages.hall = []; hasMore.hall = true;
  searchOn = true; searchQuery = '';
  csHits = []; csIdx = -1; csCur = null; csLoading = false; csDone = false;
  csSeq = 0; _csAutoPages = 0; __pages = []; __dbCalls = 0; __toasts = []; __scrollTargets = [];
  _live = {}; _older = {}; openReplies = {}; __renders = 0;
  __els.chatSearchCount.textContent = ''; __els.chatSearchCount.className = '';
  __els.chatSearchPrev.disabled = false; __els.chatSearchNext.disabled = false;
}

/* 1. csCollect — 본문·작성자·댓글·파일명 매칭, 최신 → 과거 순, 중복 없음, sys 제외 */
reset();
var list = [
  msg('a', 100, '일반 글'),
  msg('b', 200, '검색어 포함 글'),
  msg('c', 300, '다른 글', { files: [{ name: '검색어.png', type: 'image/png', data: 'x' }] }),
  msg('d', 400, '댓글 있는 글', { replies: { r1: reply('r1', 410, '댓글에 검색어'), r2: reply('r2', 420, '무관') } }),
  msg('e', 500, '안내', { sys: true }),
  msg('f', 600, '검색어 포함 글'),
  { ts: 700, text: '검색어 키 없음' }
];
var hits = csCollect(list, '검색어');
ok(hits.length === 4, 'collect count ' + hits.length);
ok(hits[0].key === 'f' && hits[1].replyKey === 'r1' && hits[2].key === 'c' && hits[3].key === 'b', 'collect order');
ok(hits[1].key === 'd', 'reply parent key');
var hits2 = csCollect(list, '뮤즈');
ok(hits2.length === 2, 'collect author/reply name');
var hits3 = csCollect([], '검색어');
ok(hits3.length === 0, 'empty list');

/* 2. csCollect — 댓글과 본문이 같은 키로 중복되지 않는다 */
reset();
var dup = [ msg('g', 100, '검색어 대화', { replies: { r1: reply('r1', 110, '검색어 대화에 답'), r2: reply('r2', 120, '검색어 다시') } }) ];
var dh = csCollect(dup, '검색어');
ok(dh.length === 3, 'body+2replies = 3, got ' + dh.length);
ok(dh[0].replyKey === 'r2' && dh[1].replyKey === 'r1' && dh[2].replyKey === null, 'body/reply order');

/* 3. csRun — 입력 시 최신 매칭으로 바로 이동 */
reset();
state.messages.hall = [ msg('m1', 100, '검색어 하나'), msg('m2', 200, '검색어 둘'), msg('m3', 300, '무관') ];
csRun('검색어');
ok(csHits.length === 2, 'run hits');
ok(csIdx === 0 && csCur.key === 'm2', 'run -> newest');
ok(__els.chatSearchCount.textContent === '1/2+', 'counter ' + __els.chatSearchCount.textContent);
ok(__scrollTargets.length === 1, 'scrolled once');

/* 4. csGo — ▲ 는 과거로, ▼ 는 최신으로, 양 끝에서 멈춘다 */
reset();
state.messages.hall = [ msg('m1', 100, '검색어 하나'), msg('m2', 200, '검색어 둘'), msg('m3', 300, '검색어 셋') ];
csRun('검색어');
ok(csIdx === 0 && csCur.key === 'm3', 'start newest');
csGo(1); ok(csIdx === 1 && csCur.key === 'm2', 'prev older');
ok(__els.chatSearchCount.textContent === '2/3+', 'counter 2/3+ ' + __els.chatSearchCount.textContent);
csGo(1); ok(csIdx === 2 && csCur.key === 'm1', 'prev oldest');
csGo(-1); ok(csIdx === 1 && csCur.key === 'm2', 'next newer');
csGo(-1); ok(csIdx === 0 && csCur.key === 'm3', 'next newest');
var before = __scrollTargets.length;
csGo(-1);
ok(__scrollTargets.length === before, 'no move when already newest');
ok(__els.chatSearchNext.disabled === true, 'next disabled at newest');

/* 5. 최신 매칭에서 ▲ 를 더 누르면 커서 조회로 과거 페이지에서 찾는다 */
reset();
state.messages.hall = [ msg('p0', 250, '무관'), msg('p2', 200, '최근 검색어') ];
hasMore.hall = true;
__pages = [[ msg('p2', 200, '최근 검색어'), msg('q1', 50, '무관'), msg('q2', 10, '옛 검색어') ]];
csRun('검색어');
ok(csIdx === 0 && csCur.key === 'p2', 'found in loaded');
csGo(1);
ok(__dbCalls === 1, 'cursor query once');
ok(csCur.key === 'q2' && csIdx === 1, 'jumped to older page hit');
ok(state.messages.hall.length === 3 && state.messages.hall.some(function(m){ return m.__key === 'q2'; }), 'older page merged: ' + state.messages.hall.length);
ok(__els.chatSearchCount.textContent === '2/2', 'counter after load ' + __els.chatSearchCount.textContent);

/* 6. 로드된 범위 0건이면 자동으로 더 찾고, 끝까지 없으면 종료 표시 */
reset();
function bulk(prefix, n, baseTs){
  var out = [];
  for(var i = 0; i < n; i++) out.push(msg(prefix + i, baseTs - i, '무관 ' + prefix + i));
  return out;
}
state.messages.hall = [ msg('x1', 300, '무관') ];
hasMore.hall = true;   /* __pages: 31건짜리 두 장 + 끝(5건) — 앞의 짧은 장은 '더 없음'이므로 채운다 */
__pages = [ bulk('a', 31, 290), bulk('b', 31, 250), bulk('c', 5, 210) ];
searchOn = true; searchQuery = '없는말';
csHits = []; csIdx = -1; csDone = false; csLoading = false; _csAutoPages = 0;
csLoadOlder(true);
ok(__dbCalls === 3, 'auto loaded three pages, got ' + __dbCalls);
ok(csHits.length === 0, 'still no hits');
ok(csDone === true, 'done when hasMore false');
ok(__els.chatSearchCount.textContent === '검색 결과 없음', 'no result label ' + __els.chatSearchCount.textContent);
ok(__els.chatSearchPrev.disabled === true, 'prev disabled at end');

/* 7. 중복 요청 방지 — 찾는 중에는 다시 조회하지 않는다 */
reset();
state.messages.hall = [ msg('y1', 100, '무관') ];
hasMore.hall = true; _csAutoPages = 6;   /* 자동 상한에 걸려 한 번만 조회 */
__pages = [[ msg('y2', 50, '무관') ]];
searchQuery = '없는말'; searchOn = true;
csLoading = true;
csLoadOlder(false);
ok(__dbCalls === 0, 'blocked while loading');

/* 8. 찾는 중 표시 */
reset();
state.messages.hall = [ msg('z1', 100, '무관') ];
hasMore.hall = true; searchQuery = '무관'; searchOn = true;
csLoading = true; csIdx = 0;
csUpdateBar();
ok(__els.chatSearchCount.textContent === '찾는 중…', 'loading label');

/* 9. csClear — 검색어가 바뀌면 이전 결과·강조를 버리고 앞선 조회를 무효화한다 */
reset();
state.messages.hall = [ msg('c1', 100, '검색어') ];
csRun('검색어');
var seqBefore = csSeq;
searchQuery = '';   /* 검색을 닫을 때와 같은 순서( searchQuery 를 먼저 지우고 csClear ) */
csClear();
ok(csHits.length === 0 && csIdx === -1 && csCur === null, 'clear state');
ok(csSeq > seqBefore, 'seq bump');
ok(__els.chatSearchCount.textContent === '', 'counter cleared when no query');

/* 10. hasMore 가 false 면 + 가 붙지 않고, ▲ 는 끝에서 종료 안내 */
reset();
state.messages.hall = [ msg('h1', 100, '검색어') ];
hasMore.hall = false;
csRun('검색어');
ok(__els.chatSearchCount.textContent === '1/1', 'no plus: ' + __els.chatSearchCount.textContent);
csGo(1);
ok(__toasts.length > 0 && __toasts[__toasts.length - 1].indexOf('더 이상 이전 결과') !== -1, 'end toast');
ok(csDone === true, 'done flag');

/* 11. 댓글 매칭은 댓글 영역을 펼친다 */
reset();
state.messages.hall = [ msg('k1', 100, '본문', { replies: { r9: reply('r9', 110, '댓글 검색어') } }) ];
csRun('검색어');
ok(csCur.replyKey === 'r9', 'reply current');
ok(openReplies['k1'] === true, 'replies opened');
ok(__els.chatSearchPrev.disabled === false, 'prev enabled');

/* 12. 검색어가 비면 강조를 지운다 */
reset();
state.messages.hall = [ msg('n1', 100, '검색어') ];
csRun('검색어');
csRun('   ');
ok(csHits.length === 0 && csCur === null && searchQuery === '', 'blank resets');

__n;
"""

    return prelude + "\n" + "\n\n".join(extract(n) for n in REAL) + "\n" + tests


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
