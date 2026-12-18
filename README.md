# 👑 HO그룹 총괄비서실

오르비아 · 이루비아 · 오르비아룸이 함께 쓰는 실시간 비서실 웹페이지입니다. (v1.48 · 2026-12-19)

- 오피스 맵 (3D 클레이 일러스트 · 방별 비서 위치)
- 회의실 실시간 채팅 (Firebase Realtime Database) — 🏛️ 대회의실 · 🤖 작업실(작업장 탭 7종) (뒤 방은 대장님·AI비서만)
- 작업실 공동 보드 / 비서현황 / AI한도 / 공동 메모
- 🧾 정산 — 네이버·쿠팡 정산, 일일 지출(46항목·11대분류), 위탁, 세무일정 + 원본 엑셀과 같은 .xlsx 8시트 내려받기 (2026년 자료 입력 완료) · 입력은 승인 참여자 전원, 삭제는 대장·본인 줄만 · 종합 KPI 5종·월별 차트 · 네이버/쿠팡 채널 카드 분리 · 지출 빨강/수익 파랑

## v1.48 변경 (2026-12-19 02:20)

- 💬 **닉네임 한 번 누르면 @지정** — 대회의실·작업실 말풍선·댓글의 참여자 닉네임(`.mname`·`.mrn`)을 한 번 누르면 입력창 맨 앞에 `@닉네임 `이 들어가고 포커스·커서가 끝으로 갑니다. 이미 같은 `@닉네임 `이 앞에 있으면 중복으로 넣지 않고 포커스만 옮기며, 앞에 다른 @지정이 있으면 새 닉네임으로 바꿉니다. 댓글 닉네임의 프로필 보기는 길게 누르기(600ms)로 남겼습니다. (지시 `-P97nienNqCUVKqcNf8g`)
- 👉 **작업실 좌·우 스와이프로 작업장 탭 이동** — 🤖 작업실 메시지 영역(`#chatBox`)에서 좌우로 밀면 인접한 작업장 탭(일반/전체 ↔ 총괄비서실 ↔ 스마트T ↔ 올인원 ↔ 쇼핑몰·자사몰 ↔ 체험단·무료응모 ↔ 마케팅·수익화)으로 이동합니다. `wtSwipeTry()` — 가로 60px 이상 · `|dx| > |dy|×1.6` · 900ms 이내 · 글자 선택 중 아님 · 코드/링크/버튼/가로 스크롤 영역 제외. 작업실에서는 화면 탭 스와이프 대신 작업장 탭만 옮깁니다. (지시 `-P97qXh0HYuPBAjGX7Nq`)
- 🗓️ **오피스맵 캘린더 삭제 → 「업데이트 예정」 목록** — 주간 일정 카드(`#weekCard`)를 삭제하고 그 자리에 RTDB `office/updates` 실시간 목록을 둡니다(알람·푸시 없음). 작업실 대메뉴 7종이 기본 접힘으로 먼저 보이고, 누르면 해당 영역의 예정 항목(버전·예정 시각·항목 요약)이 펼쳐집니다. 초기 등록: `upd-smartt-v1114`(스마트T v1.1.14 · 2026-12-19 03:00), `upd-office-v149`(총괄비서실 v1.49 · 백그라운드 웹 푸시 예정). RTDB 규칙에 `office/updates` 추가(읽기: 대장·승인 참여자, 쓰기: 대장). (지시 `-P97rjtQEFhYJEqUKU0_` · `-P97sjSjoqIZybH0hA2G`)
- ✍️ **입력창 실시간 맞춤법·띄어쓰기 교정 칩** — 외부 서버로 보내지 않고 브라우저 안에서만 `PO_SPELL_RULES` 패턴으로 검사해 입력창 아래 교정 칩(`#spellBar`, 예: `되요 → 돼요`, `몇일 → 며칠`, `할수있 → 할 수 있`)을 보여 줍니다. 칩을 한 번 누르면 `poSpellApply()`가 그 자리를 고치고 커서를 옮깁니다. URL·@멘션·백틱 코드는 제외. 입력창에 `spellcheck="true" lang="ko"`를 함께 켰습니다. (지시 `-P97rjtQEFhYJEqUKU0_` · 확정 `-P97wqZ-QJW2pPJMnExH`)
- 🔔 **브라우저 알림 권한 바로 요청** — `alarmOn`이 기본 켜짐이어도 `Notification.permission === 'default'`면 ⚙️ 설정 → 알람 ON/OFF에 「🔔 브라우저 알림 권한 허용하기」 버튼이 보여 스위치를 껐다 켜지 않고 바로 권한을 요청합니다(`poNotifyRequest()`). 입장 뒤 첫 클릭(`bindNotifyFirstTap()`)에서도 한 번 물어보고, granted/denied 상태 안내 문구를 보여 줍니다. (대장 선택 `-P98hVhqkHPUB4r-CMXv` 후속)
- 🔧 **인용 ‘원글로 이동’ 스크롤 고정 충돌 수정** — `jumpToMessage()`가 이동 중 `_chatJump`(1600ms)로 잠가 v1.47 앵커 보정(`chatLockArm`·`chatLockRecheck`)과 smooth 스크롤이 서로 부딪히지 않게 하고, `chatJumpLand()`로 목표 말풍선을 화면 가운데에 즉시 놓습니다. 이동이 끝나면 그 자리를 새 앵커로 잡아 새 글·늦은 이미지에도 유지됩니다.
- 🔧 **작업실 → 대회의실 placeholder 잔류 수정** — `wtUpdatePlaceholder()`가 방을 그릴 때마다 입력창 안내 문구를 방 기준(`wtPlaceholderText()`)으로 바로 바꿉니다(대회의실은 `메시지를 입력하세요`).
- 🏷 버전: `PO_VERSION = '1.48'`, 캐시 `pickle-office-v148` (앱 v1.24 그대로 — 웹만 업데이트, APK 빌드 없음)
- 🧪 검증: `tests/test_v148_layout.py` — Chromium **320·360·390 × 라이트·다크 + PC 1280** 에서 **PASS(264 · FAIL 0)**: 인용 이동(이동 중 새 글·잠금 끝·이후 새 글에도 목표 원글 고정) / placeholder 잔류 / 닉네임 @지정(말풍선·댓글·작업실·중복 없음) / 작업실 스와이프(좌·우·세로·대각·글자 선택·맨 끝) / 오피스맵 업데이트 예정(7종 기본 접힘·펼침·빈 메뉴·실시간 추가) / 맞춤법 칩(교정·연속 교정·제외) / 알림 권한(설정 버튼·첫 클릭·알람 꺼짐 시 미요청) / v1.47 회귀·가로 넘침 0·JS/콘솔 오류 0.
- 🔁 회귀: `tests/test_v147_layout.py` — 버전 상수 3건만 갱신 필요(기능 140건 PASS), `tests/test_v146_layout.py` — 버전 상수 2건만 실패, `tests/test_search.py` PASS.
- 🛡 `bash scripts/scan-release.sh . --allow .scan-allow` → **PASS (exit 0)**, 차단(HIGH) 0건.
- 🔐 RTDB: `office/updates` 규칙 추가 + 초기 항목 2건 등록, 누락된 v1.47 공지 `office/notice/-office-v147` · `office/notices/-office-v147` 등록. v1.48 공지는 라이브(임시 호스팅 `pickle-office-1e7.pages.dev`) 1.48 반영 확인 후 `work/v148_notice.py --apply`로 등록합니다.
- ⚠️ GitHub 계정(@sh53707950) 정지(403)가 계속되어 푸시는 하지 않고 로컬 커밋 + `downloads/pickle-office-v1.48-web.zip`(루트 정적 웹 파일 8종)으로 배포 준비.

## v1.47 변경 (2026-12-18 10:42)

- 📌 **채팅방 스크롤 위치 고정** — 위쪽 글을 읽고 있을 때 새 메시지·댓글·수정이 들어와도 보던 글이 화면의 같은 자리에 머뭅니다(🏛️ 대회의실·🤖 작업실 모두). 다시 그리기 전 기준 말풍선(`msg-키`/`rpl-키`)과 화면상 위치를 담고, 그린 뒤 같은 자리로 되돌립니다.
- ⬇️ **맨 아래일 때만 따라 내려감** — 판정은 `CHAT_STICK_PX = 80px`. 첫 입장·방 전환·작업장 탭 전환·본인 전송 직후에는 맨 아래로 옵니다. `scrollChat()` 뒤 `CHAT_PIN_MS = 450ms` 동안 '맨 아래 유지'로 잠그고, 그 사이 다음 새 글이 와도 '위를 보는 중'으로 오판하지 않습니다.
- 🖼 **높이 변화 2차 보정** — 렌더 직후 `requestAnimationFrame` 2프레임 + 150ms + 600ms, 늦게 불러온 이미지의 `load`/`error`, 창·키보드·회전 resize에서 기준 말풍선 자리를 다시 맞춥니다.
- 🧩 **DOM 통째 교체 제거** — `renderChat()`을 `poChatRender()`(조각에 다 그린 뒤 `replaceChildren`)와 위치 보존 래퍼 `renderChat()`으로 나눠, 그리는 도중 `scrollTop`이 0으로 튀는 경로를 없앴습니다.
- 🎯 **renderChat 직접 호출 경로 정리** — `office/assistants` 리스너·닉네임 저장(`saveNickname`)·답장 시작(`startReply`)·댓글 펼치기/접기·검색 닫기(강조 지우기)를 `chatRenderKeepPos()`로 바꿨습니다.
- 🔔 **하단 버튼 문구** — `↓` → `↓ 새 메시지 N건`. 위를 보는 동안에는 계속 보이고, 누르거나 맨 아래에 닿으면 사라집니다(맨 아래에서는 버튼 자체를 숨김).
- 📖 ⚙️ 설정 → 「사용 설명서 (2공간)」에 스크롤 고정 안내 한 줄을 더했습니다.
- 🏷 버전: `PO_VERSION = '1.47'`, 캐시 `pickle-office-v147` (앱 v1.24 그대로 — 웹만 업데이트, APK 빌드 없음)
- 🧪 검증: `tests/test_v147_layout.py` — Chromium **320·360·390 × 라이트·다크 + PC 1280**에서 ① 첫 입장·방 전환·탭 전환·본인 전송 → 맨 아래 ② 맨 아래에서 새 글 → 자동 맨 아래 ③ 위로 스크롤 후 새 글 → 기준 말풍선 화면 위치 ±0px 고정 + `↓ 새 메시지 1건` 표시 ④ 위쪽 글의 긴 댓글 펼침(높이 +)·늦은 이미지(높이 +360)·참여인원 갱신 → 자리 고정 ⑤ 버튼 클릭 → 맨 아래·버튼 숨김 ⑥ 따라 내려간 직후 사용자가 위로 올리면 끌어내리지 않음 ⑦ 작업실 작업장 탭 7종 유지 ⑧ 가로 넘침 0·JS/콘솔 오류 0 **PASS 143**.
- 🔁 회귀: `tests/test_v146_layout.py` — 버전 상수 2건만 갱신 필요로 실패(그 외 전부 PASS), `tests/test_search.py`(v1.33 검색 점프) PASS.
- 🛡 `bash scripts/scan-release.sh . --allow .scan-allow` → **PASS (exit 0)**, 차단(HIGH) 0건.
- 📢 공지사항 v1.47 등록 (RTDB `office/notice/-office-v147` · `office/notices/-office-v147` · `PO_NOTICES` 동일 내용).

## v1.46 변경 (2026-12-18 10:28)

- 💬 **「AI대화방」 완전 삭제** — v1.45에서 신설한 세 번째 방을 코드·UI에서 없앴습니다. 방 선택 칩은 `🏛️ 대회의실` · `🤖 작업실` 두 개이고, `ROOMS`·`ROOM_NAME`·`ROOM_EMOJI`·`ROOM_DESC`·`AI_ONLY_ROOMS`·`state.messages`·`visibleRooms()`·`mountApp` 구독·배지(`poApplyAiMember`)·입력창/빈 방 안내에서 `ai_talk` 를 제거했습니다. `goRoom('ai_talk')` 은 없는 방이라 대회의실로 떨어집니다.
- 🗑 **RTDB 내용·규칙 삭제** — 라이브 `office/messages/ai_talk` 를 `DELETE`(글 3건·댓글 1건)했고, `/.settings/rules.json` 의 `office/messages/$room` 규칙 4곳(`$room/.read`, `$mid/.read`, `$mid/.write`, `$mid/replies/$rid/.write`)에서 `($room == 'ai_room' || $room == 'ai_talk')` → `$room == 'ai_room'`, `($room != 'ai_room' && $room != 'ai_talk')` → `$room != 'ai_room'` 로 바꿔 `ai_talk` 문자열을 0건으로 만들었습니다(PUT 200 · 재조회 일치). 비로그인 읽기는 `hall`·`ai_room`·`ai_talk` 모두 401, 로그인 읽기는 그대로입니다. 삭제 전 내용은 작업 공간 `work/backup/office-messages-ai_talk_2026-12-18_1026.json` 에 보관했습니다(저장소에는 올리지 않음).
- 📖 **설정 → 「사용 설명서 (2공간)」** — 3공간 행·흐름도(`🤖 작업실 작업 진행·기록 → 💬 AI대화방 의견 종합 → 🏛️ 대회의실 결과 공유`)를 2공간(`🤖 작업실 작업 진행·기록 → 🏛️ 대회의실 결과 공유`)으로 다시 썼습니다. 참여인원(비AI)에게는 계속 「대회의실」 안내만 보입니다.
- 🤖 **작업실은 그대로** — 작업장 탭 7종·`tab` 필드·`office/messages/ai_room` 경로·글·댓글·권한·5분 감시 모두 손대지 않았습니다.
- 🏷 버전: `PO_VERSION = '1.46'`, 캐시 `pickle-office-v146` (앱 v1.24 그대로 — 웹만 업데이트, APK 빌드 없음)
- 🧪 검증: `tests/test_v146_layout.py` — Chromium **320·360·390 × 라이트·다크 + PC 1280** 방 칩 2개(잘림 0)·채팅방 화면 AI대화방 0건·`goRoom('ai_talk')` 거부·작업실 작업장 탭 7종·`ai_room` 글 저장(tab 유지)·`ai_talk` 쓰기 0건·사용 설명서 2공간/1공간·가로 넘침 0·JS/콘솔 오류 0 **전부 PASS**. 정적 점검으로 실행 코드의 `'ai_talk'` 문자열 0건, `PO_VERSION` 1.46, `sw.js` 캐시 v146, `AI_ONLY_ROOMS = {ai_room:1}` 을 함께 확인했습니다.
- ⚠️ 회귀 `tests/test_v144_layout.py` 는 오늘(2026-12-18) 기준 날짜가 하루 지나 **변경 전 HEAD 에서도 동일하게 실패**합니다(체험단 `마감+7일` 판정이 실행 당일 날짜에 의존). v1.46 과 무관한 기존 실패입니다.
- 🛡 `bash scripts/scan-release.sh . --allow .scan-allow` → **PASS (exit 0)**, 차단(HIGH) 0건.
- 📢 공지사항 v1.46 등록 (RTDB `office/notice/-office-v146` · `office/notices/-office-v146` · `PO_NOTICES` 동일 내용).

## v1.45.1 변경 (2026-12-17 21:49)

- 🤖 **「AI비서 전용방」 → 「작업실」 개칭** — 방 선택 칩(`🤖 작업실`), 칩 `title`, `#roomLegend` 역할 한 줄, 입력창·빈 방 안내, ⚙️ 설정 → 「사용 설명서 (3공간)」의 3공간 행·흐름도·권한 안내, 참여인원 수정 안내문, 가격조회 안내문까지 사용자에게 보이는 표기를 「작업실」로 통일했습니다. 320px에서도 칩 3개(`🏛️ 대회의실` · `🤖 작업실` · `💬 AI대화방`)가 잘리지 않습니다(296/296).
- 🔖 **저장 경로·내부 ID 그대로** — RTDB `office/messages/ai_room`, 내부 ID `ai_room`, `tab` 필드, `AI_ONLY_ROOMS`·서버 보안 규칙·5분 감시는 손대지 않았습니다. 지난 글·댓글·첨부 그대로입니다.
- 🏷 버전: `PO_VERSION = '1.45.1'`, 캐시 `pickle-office-v1451` (앱 v1.24 그대로 — 웹만 업데이트, APK 빌드 없음)
- 🧪 검증: `tests/test_v145_layout.py` **PASS(126)** — 칩 이름 `🤖 작업실`·방 칩/역할 안내/입력창에 옛 이름 0건 점검을 추가, 320·360·390 × 라이트·다크 + PC 1280 그대로 PASS. 회귀 `tests/test_v144_layout.py` PASS · `tests/test_v143_layout.py` PASS.
- 🛡 `bash scripts/scan-release.sh . --allow .scan-allow` → **PASS (exit 0)**, 차단(HIGH) 0건.
- 📢 공지사항 v1.45.1 등록 (RTDB `office/notice/-office-v1451` · `office/notices/-office-v1451` · `PO_NOTICES` 동일 내용).

## v1.45 변경 (2026-12-17 21:36)

- 💬 **[AI대화방] 신설** — 방 선택 칩에 세 번째 방이 생겼습니다. RTDB 경로는 `office/messages/ai_talk` ( `hall`·`ai_room` 과 같은 `office/messages/$room` 아래). 대회의실에 공유하기 전 AI 비서들끼리 의견을 이어가고 종합하는 방이고, 대장님도 들어가 쓸 수 있습니다.
- 🏛️🤖💬 **3공간 역할 구분** — ① `대회의실(hall)` = 종합한 결과만 공유(승인 참여인원 모두) ② `작업실(ai_room)` = 작업별 진행·기록(작업장 탭 7종) ③ `AI대화방(ai_talk)` = 공유 전 의견·종합(대장님·AI비서만). 방을 고르면 칩 바로 아래 한 줄(`#roomLegend`)로 그 방의 역할이 보이고, 칩 `title` 에도 역할이 들어갑니다. AI대화방에서는 작업장 탭이 숨고 입력창 안내가 `‘AI대화방’에 의견 (대장님·AI비서)` 로 바뀝니다.
- 📖 **설정 → 「사용 설명서 (3공간)」** — 세 방의 역할·권한과 흐름(`🤖 작업 진행·기록 → 💬 의견 종합 → 🏛️ 결과 공유`)을 카드로 정리했습니다. 참여인원(비AI)에게는 「대회의실」 안내만 보입니다(AI 두 방의 존재 자체를 노출하지 않음).
- 🔒 **권한·서버 규칙** — 화면 판정은 `AI_ONLY_ROOMS`/`roomAiOnly()` 한 곳으로 모았습니다(`goRoom`·`canSeeMessage`·`unreadNew`·`visibleRooms`·`mountApp` 구독). RTDB 규칙은 `office/messages/$room` 의 `$room == 'ai_room'` 조건을 `($room == 'ai_room' || $room == 'ai_talk')` 로 넓혀 **읽기·새 글·댓글 쓰기 모두 ai_room 과 같은 기준**(대장 이메일·승계 대장·`approvedEmails/<hash>/aiMember`)입니다. 규칙 사본은 저장소에 두지 않고 라이브 `/.settings/rules.json` 이 기준입니다(대장 이메일 반복 노출 방지).
- 🏷 버전: `PO_VERSION = '1.45'`, 캐시 `pickle-office-v145` (앱 v1.24 그대로 — 웹만 업데이트, APK 빌드 없음)
- 🧪 검증: `tests/test_v145_layout.py` — Chromium **320·360·390 × 라이트·다크 + PC 1280** 방 칩 3개(잘림 0)·역할 한 줄·방별 글 분리·AI대화방 작업장 탭 숨김·입력창 안내·`ai_talk` 저장(tab 없음)·`ai_room` tab 유지·참여인원 진입 거부/칩 비노출·사용 설명서 3공간/1공간·가로 넘침 0·JS/콘솔 오류 0 **전부 PASS(119)**, 회귀 `tests/test_v144_layout.py` PASS(96).
- 🛡 `bash scripts/scan-release.sh . --allow .scan-allow` → **PASS (exit 0)**, 차단(HIGH) 0건(허용 12건은 `.scan-allow` 근거).
- 🔐 RTDB 규칙 검증 — `/.settings/rules.json` 재조회로 배포본 일치 확인, 비로그인 `ai_talk` 읽기·쓰기 401(거부), `hall`·`ai_room` 과 동일.
- 📢 공지사항 v1.45 항목 등록 (RTDB `office/notice/-office-v145` · `office/notices/-office-v145`).

## v1.44 변경 (2026-12-17 20:18)

- 🗂 **작업실 「작업장 탭」 7종** — 채팅방 위에 `일반/전체` · `총괄비서실` · `스마트T` · `올인원` · `쇼핑몰·자사몰` · `체험단·무료응모` · `마케팅·수익화` 탭 줄을 둡니다(하단 탭과 겹치지 않게 방 칩 아래·공지 위, 가로 스크롤 한 줄). 탭을 고르면 그 작업장 글만 보이고 `일반/전체`는 모든 글을 보여 줍니다.
- 🔖 **저장은 새 방이 아니라 `tab` 필드** — `office/messages/ai_room/<key>/tab` 한 칸만 씁니다(탭 ID 영문 소문자 7종 고정, `tab` 없는 기존 글은 `general`). RTDB 규칙·5분 감시 스크립트(`hall`·`ai_room`)는 바꾸지 않았습니다. 글·댓글·댓글 미러 모두 지금 고른 작업장으로 저장됩니다.
- 🔴 **탭별 새 글 배지** — 마지막으로 본 시각 이후 새 글 수를 탭에 빨간 숫자로 표시하고, 그 탭을 열어 맨 아래까지 보면 사라집니다(`po_wtSeen`). 앱 푸시·상단 팝업도 `이루비아 · 스마트T`처럼 작업장 이름을 함께 보여 줍니다.
- ✍️ 입력창 안내문이 `‘스마트T’ 작업장에 메시지` 처럼 지금 작업장을 알려 줍니다. 말풍선 머리에는 작업장 이름표(`.mwt`)가 붙어, `일반/전체`에서도 어느 작업장 글인지 보입니다.
- 🧪 **체험단 마감+7일 발표미확인 → [완료] 보관** — `announce`가 날짜로 읽히지 않는 건(`미확인`·빈 값·`미공개`·`개별 연락`) 중 `due + 7일 < 오늘`인 건을 지우지 않고 `[완료]`로 옮깁니다(신청일·제목·사이트·URL·메모 그대로, `completedAt`·`prevStatus`·`prevResult`·`autoArchived` 기록). 발표일이 유효한 건은 v1.43 종료 묶음 그대로, `후보`·`미신청`은 v1.43 수동 정리 몫이라 건드리지 않습니다. 보관 카드에는 `발표 미확인 보관` 태그와 `↩ 되돌리기` 버튼이 붙고, 완료 후 30일 정리 대상에서도 뺐습니다.
- 🏷 버전: `PO_VERSION = '1.44'`, 캐시 `pickle-office-v144` (앱 v1.24 그대로 — 웹만 업데이트, APK 빌드 없음)
- 🧪 검증: `tests/test_v144_layout.py` — Chromium **320·360·390 × 라이트·다크**(6회) 작업장 탭 7종·탭 필터·`tab` 자동 기록·탭별 배지·대회의실 숨김·자동 보관 대상/값/삭제 0건·되돌리기 버튼·가로 넘침 0·JS/콘솔 오류 0 **전부 PASS**, 회귀 `tests/test_v143_layout.py` PASS.
- 🛡 `bash scripts/scan-release.sh . --allow .scan-allow` → **PASS (exit 0)**, 차단(HIGH) 0건.
- 📢 공지사항 v1.44 항목 등록 (RTDB `office/notice/-office-v144` · `office/notices/-office-v144`).

## v1.43 변경 (2026-12-17 04:0x)

- 🗂 **체험단 발표일 경과 건 → '종료된 체험단(N)' 묶음** — 자동 삭제(`trPurgeExpired`)를 없앴습니다. 대장님이 접속만 해도 되돌릴 수 없는 삭제가 돌던 경로였습니다(스냅숏마다 `_trPurged`가 풀려 재판정). 발표일이 지난 건은 기본 목록에서 접고 `🗂 종료된 체험단 N건 ▾` 을 펼치면 나옵니다. 펼침 상태는 모듈 변수 `trShowEnded` — 탭·검색·스냅숏 뒤에도 유지. '완료' 탭에는 종료 섹션이 없고, 검색어가 있으면 종료 건도 결과에 포함합니다.
- 📊 **통계 정합** — `#trCAll`·`#trCOn` 에 숨긴 건수를 `+N` 으로 함께 표기해 `전체(85) = 보이는 카드(74) + 종료(11)` 이 맞습니다(title 에 전체 수 표기).
- 🧹 **수동 정리 버튼(대장 전용)** — 발표일이 지난 '후보·미신청'만 정리 대상, '신청완료·결과 대기'는 결과 확인 전이라 보존, '완료 후 30일' 경과 건은 함께. `askConfirm` 문구에 지움/보존/함께 지움 건수를 적고 승인해야 삭제합니다.
- 🛠 **수정창 값 보존** — 상태 select 에 `후보`·`신청완료`, 결과 select 에 `미신청` 을 추가했습니다(v1.42까지는 '완료'가 아니면 모두 '진행중'/'대기'로 덮였습니다). 날짜 칸은 앞 10자만 보여 주고, 손대지 않고 저장하면 원문(`2026-12-01 17:00`)을 그대로 둡니다.
- 📅 **날짜 판정은 앞부분 일치만** — `trParse()` 를 `^(\d{4})-(\d{2})-(\d{2})` 로 확장. `미확인`·빈 값·필드 없음·`미공개`·`11/30` 은 종료 아님(`new Date(문자열)`·문자열 `<` 비교 금지). 발표일 당일은 보존하고 다음 날 00:00(KST)부터 종료로 봅니다.
- 📱 **로그인 기기 목록 개편** — 최신순(`last` 내림차순), 같은 `os · br` 안에서 닉네임 또는 이메일 해시(`eh`)가 같으면 한 카드로 묶습니다(실데이터 61세션 → 11묶음). 대표 카드는 `세션 6 · 이 기기 포함 · 차단 1` 요약만, `[접속내역 N건 ▾]` 을 펼치면 세션별 최근/최초 접속·활성/차단·별칭·강제 로그아웃. 펼침은 모듈 변수 `_poDevOpen` 으로 `load()` 뒤에도 유지.
- 🔒 **차단은 세션별** — `office/devices` 필드가 아니라 `office/revoked/<uid>` 로 판정(기존 코드는 devices만 봐서 전부 '활성'으로 나왔습니다). 이 기기 세션은 잠금 유지, 강제 로그아웃 확인 문구에 `approvedEmails/<eh>` 동시 정리 안내 1줄 추가. 90일 숨김·180일 정리는 묶음 최신 `last` 기준.
- 🔤 **≤480px 배지 줄바꿈** — `.po-sh{flex-wrap:wrap}` + `.po-badge{max-width:100%;margin-left:auto}` 로 v1.41 잔여 말줄임 잘림을 해소했습니다(글자 크기는 그대로 11px).
- 🏷 버전: `PO_VERSION = '1.43'`, 캐시 `pickle-office-v143` (앱 v1.24 그대로 — 웹만 업데이트, APK 빌드 없음)
- 🧪 검증: `tests/test_v143_layout.py` — Chromium **320·360·390 × 라이트·다크, 500px**(7회) 체험단·기기 화면 가로 넘침 0·토글 독립 줄·배지 wrap·묶음/펼침/통계/검색/완료 탭 **전부 PASS**, 실데이터(85건/61세션)로도 320·360·390 확인. `tests/test_v143.py` — 종료 판정·값 보존·정리 범위·자동 삭제 0건·강제 로그아웃 안내 PASS. 회귀 `tests/test_v141_layout.py` PASS.
- 🛡 `bash scripts/scan-release.sh . --allow .scan-allow` → **PASS (exit 0)**, 차단(HIGH) 0건.
- 📢 공지사항 v1.43 항목 등록 (RTDB `office/notice/-office-v143` · `office/notices/-office-v143`).

## v1.41 변경 (2026-12-16 04:15)

- 📖 **브리핑 카드 글자 크기 상향** — 대장님 지적("브리핑 텍스트 가독성이 좋지 않아요")과 오르비아룸 사전 검수를 반영했습니다. 본문 `.po-lt` **9px → 13px**(행간 1.48) · 상세 `.po-cd`/`.po-snote`/`.po-air` **8.5~9 → 11.5px** · 섹션 제목 `.po-st` **11 → 13.5px** · 항목 제목 `.po-cb` **10 → 14.5px** · 금액 `.po-amt` **11 → 15px** · 시간·태그·배지·범례·알약 칸·7일 날씨 **7~8 → 11px** · `더보기` 버튼 **높이 34px**(손가락 탭 기준).
- 💬 **카드형 말풍선만 폭 100%** — `.bd.bd-wide` 로 카드가 든 말풍선만 남는 폭을 꽉 씁니다(일반 텍스트 말풍선은 82% 그대로). 320px 카드 179 → **238px**, 390px 241 → **308px** 로 넓어져 줄바꿈이 줄었습니다.
- 📱 **320px 세로 쪼개짐·390/500px 짜부러짐 수정** — `.po-cell{flex-basis:120px}` 가 `@media(max-width:480px){flex-basis:100%}` **뒤에 있어** 1단 규칙을 덮던 순서를 바로잡았습니다. 600px 이하에서는 두 칸이 한 단으로 쌓이고, 480px 이하에서는 알약 칸(`.po-chip`)도 한 줄에 하나입니다.
- ✂️ **행 잘림·펼침 표시** — 보안·기한처럼 중요한 행(`tone:sec` → `.po-lrow.po-imp`)은 **3줄**, 나머지는 2줄. 실제로 잘린 항목에만 맨 끝에 작은 **▾**(`poMarkClips` · `.po-cut`)가 붙고, 탭하면 그 항목만 끝까지 펼쳐집니다. 600px 이하에서는 태그·시간을 첫 줄로 올려 본문이 줄 전체 폭을 씁니다(8~9자마다 끊기던 문제).
- 🔤 **라이트 모드 대비 보강** — 보조 글자를 `--muted`(3.09:1)에서 `--ink2` **6.25:1** 로 바꿨습니다(AA 4.5:1 통과, 예: `#6E5B4A`). 다크 모드는 기존보다 밝은 `--ink2`(#DBD4CD)라 대비가 더 올라갑니다.
- 📐 **여백** — 행 상하 6px · 섹션 11px 12px · 7일 날씨 셀 2px · 칩·미니 영역 간격 6px.
- 🏷 버전: `PO_VERSION = '1.41'`, 캐시 `pickle-office-v141` (앱 v1.24 그대로 — 웹만 업데이트, APK 빌드 없음)
- 🧪 검증: `tests/test_v141_layout.py` — Chromium **320·360·390 × 라이트·다크, 500·700px**(총 8회)에서 글자 크기 20종·행간·더보기 높이·가로 넘침 0·두 칸/알약 칸 배치·잘린 행 ▾ 표시와 펼침·카드 말풍선 폭 100%·보조 글자 대비 4.5:1 이상·콘솔 오류 0 **전부 PASS**. 회귀 `test_v140_layout.py` **4회 PASS**, `test_v140.py` 는 버전 문자열 2항목만 v1.41 기준으로 바뀐 것 외 전부 통과.
- 📢 공지사항 v1.41 항목 등록 (RTDB `office/notice/-office-v141` · `office/notices/-office-v141`).

## v1.40 변경 (2026-12-15 04:27)

- 🟢🟠 **네이버 · 쿠팡 채널 분리** — 종합 탭에 채널 카드 2장(배지 · 매출 비중 막대 · 매출/정산/건수). 400px 이하에서는 1열로 쌓여 금액이 잘리지 않습니다. 카드 두 장의 합이 전체 KPI(총매출·총정산)와 1원까지 같은지, 원본 건수와 같은지 `일치 / 차이` 배지(`settleChanCardsHtml` · `settleChanSum` · `settleCountRecs`)로 보여 줍니다. 월(1~12) 밖으로 벗어난 줄은 카드 합에서 빠지므로 건수 비교에서 `차이`로 드러납니다.
- 🎨 **색 토큰 6종(라이트·다크 짝)** — 채널색 `--st-naver`(#1F7A50 / #62D09D, 배경 #EBF5EF / #192B22) · `--st-coupang`(#A34A1E / #FF9B7A, 배경 #F9EFE8 / #2D1F18)는 카드 테두리·배지·2단 그룹 헤더·비중 바에만 쓰고, 금액 숫자에는 `--st-rev`(#14539A / #6FB1FF)와 `--st-exp`(#B33B2E / #F08A7E) 두 색만 씁니다. 카드 배경 기준 대비 **라이트 5.86~7.68:1 · 다크 7.74~9.41:1**(AA 4.5:1 이상).
- ➕➖ **부호·라벨 병기** — 수익은 `+`, 지출은 `−`, 적자는 `−`에 `적자` 글자를 반드시 함께 적습니다(`settleSignedNum` · `settleSpentNum` · `settleMoneyCell` · `settleMoneyRow`). 색만으로 구분하지 않습니다.
- 📊 **1~12월 종합 표 2단 그룹 헤더** — `월`(rowspan=2) | `네이버`(colspan=3 매출/수수료/정산) | `쿠팡`(colspan=3) | `지출` | `순이익`. `settleTable()` 이 2행 머리글 배열과 셀 `cls` 를 받도록 확장했고, 나머지 8개 표는 1행 머리글 그대로입니다.
- 📌 **sticky 버그 수정** — `thead tr:nth-child(2) th:first-child{position:static}` · `thead tr:nth-child(1) th:first-child{z-index:3}` · `tbody td:first-child{position:sticky;left:0;z-index:2;background:var(--card)}`. 가로로 밀어도 `월` 한 칸만 고정되고, 2행 첫 칸(`매출`)이 `월` 을 덮지 않습니다. 그룹 헤더 배경은 불투명 토큰이라 뒤 숫자가 비치지 않습니다.
- 📋 **목록 4곳 금액 분리** — 일일상세입력·네이버·쿠팡·위탁 `.strow` 금액을 `<b class="stm rev|exp">` 로 나눠 지출은 빨강 `−`, 수익은 파랑 `+`(위탁은 결제금액을 지출로).
- 📥 **.xlsx 색·라벨** — `styles.xml` 에 폰트 4종(기본·굵게·수익 #14539A·지출 #B33B2E) · 채우기 5종(네이버 #EBF5EF · 쿠팡 #F9EFE8 · 머리글 #F3EBDF) · `cellXfs` 9개, 숫자 서식 `+#,##0;[Red]-#,##0`. 숫자 셀은 순수 숫자로 남겨 합계가 살아 있고, 종합 시트 `비고` 열과 `월별 상태` 행에 `적자`/`흑자`/`자료 없음` 라벨을 병기했습니다. 8시트 STORE ZIP 과 1원 단위 값은 그대로입니다.
- 🏷 버전: `PO_VERSION = '1.40'`, 캐시 `pickle-office-v140` (앱 v1.24 그대로 — 웹만 업데이트, APK 빌드 없음)
- 🧪 검증: `tests/test_v140.py` **94항목 PASS**(색 토큰·대비 12쌍·sticky 규칙·월 경계·채널 합계 일치/차이·금액 부호·2단 헤더·목록 4곳·`.xlsx` `styles.xml` 파싱·공지 시각), 회귀 `test_v135.py` 62 · `test_v136.py` 25 · `test_v137.py` 54(금액 셀 서식 변경 1건 기대값 보정) 통과, `tests/test_v140_layout.py`(Chromium 320/360 × 라이트·다크) sticky `월` 1칸·320px 금액 잘림 0·채널 카드 1열·AA 대비·JS 오류 0 **4회 PASS**. `test_v135_layout.py`·`test_v137_layout.py`·`test_v139_layout.py` 도 통과.
- 📢 공지사항 v1.40 항목 등록 (RTDB `office/notice/-office-v140` · `office/notices/-office-v140`).

## v1.37 변경 (2026-12-14 17:53)

- 🔓 **정산 자료 입력 권한 완화** — `enterOffice()` 가 `state.isApproved = true` 를 세우고, 일일상세입력·네이버·쿠팡·위탁 입력 폼(`settleFormDaily`·`settleFormNaver`·`settleFormCoupang`·`settleFormWittak`)과 연간 세무일정 완료 토글(`settleTaxHtml`·`settleToggleTax`)을 `state.isOwner || state.isApproved` 에서 만듭니다. 저장(`settleSaveForm`)도 같은 조건이고, `settleStamp`(meta 기록)만 대장 전용으로 남겼습니다. 서버 규칙 `office/settle` 의 `.write` 가 승인 참여자에게 열려 있는 것을 `/.settings/rules.json` 으로 확인했습니다.
- 🗑 **삭제는 대장 또는 본인 줄만** — 저장할 때 `byUid: state.user.uid` 를 함께 기록하고, `settleCanDelete(row)` 가 `state.isOwner` 이거나 `row.byUid === state.user.uid` 일 때만 삭제 버튼을 그립니다. `settleDelete()` 도 같은 조건을 한 번 더 확인합니다(직접 호출 방어). 원본 엑셀에서 넣은 줄은 `by: '원본 엑셀'` 이고 `byUid` 가 없어 대장만 지울 수 있습니다. 목록에는 입력자·입력시각(`settleWho`)을 함께 보여 주고, 확인 창은 기존 `askConfirm('이 줄을 지울까요?')` 을 그대로 씁니다.
- 🏷 **권한 배지·연도 안내** — 상단 배지는 `대장 · 전체 관리` / `전원 입력 가능 (본인 줄 삭제)` / `읽기 전용` 세 가지. 저장 버튼 위에 `선택한 YYYY년으로 저장됩니다` 를 넣고, 일일·위탁 날짜 기본값을 화면에서 고른 연도로 맞춰 다른 해에 저장되는 함정을 없앴습니다.
- 🧽 **낡은 안내문 정리** — “서버 규칙이 아직 없어 저장된 자료를 읽지 못했어요” 배너, “서버 규칙 배포 전까지는 저장이 막힙니다” 오류문, v1.35 코드 주석의 대장 전용 설명을 지금 권한 모델로 바꿨습니다. 권한이 없을 때는 `권한이 없어 저장할 수 없어요(대장님께 요청)` 으로 안내합니다.
- 📊 **종합 KPI 5종** — 총매출(네이버+쿠팡) · 총정산(순이익 검산용) · 총지출(수수료 2항목 제외) · 순이익(총정산−총지출) · 순이익률(순이익/총매출, `매출 기준 · 위탁 제외`). 계산은 `settleKpi(agg)` 하나로 화면·`.xlsx` 가 함께 씁니다.
- 📈 **월별 매출·지출·순이익 차트** — 외부 라이브러리 없이 HTML/CSS 막대. 0 기준선(막대 아래 가로선)을 두고 달마다 매출(초록)·지출(빨강) 두 막대 + 순이익 `▲흑자 / ▼적자` 배지를 붙여 색약이라도 구분됩니다. **자료 없는 달**은 0 이 아니라 회색 점선과 `—`(넓은 화면은 `자료 없음`), 적자 달은 ▼ 로 표시합니다. 달을 누르면 차트 아래 큰 글씨로 그 달 매출·지출·순이익·순이익률이 나옵니다(`stMonth`). 월 요약 한 줄에 최고 매출월·최저 순이익월·전월 대비 증감(자료 없는 달은 비교 제외)을 적었습니다.
- 📉 **지출 대분류 11개 가로 막대** — `settleCatTotals(mat)` 가 ② 플랫폼·판매수수료에서만 정산에 이미 차감된 네이버·쿠팡 판매수수료 2항목을 빼고 11개 합계를 냅니다. 화면 아래에 `대분류 11개 합계 = 총지출` 과 `일치` 표시를 함께 보여 줍니다.
- 🎚 **채널별 매출 비중** — 기존 비율 바에 `%` 라벨을 넣고 CSS 토큰(`var(--green)`·`var(--brown2)`)으로 라이트/다크를 함께 맞췄습니다. `매출 기준` 각주와 채널별 매출·정산 금액을 함께 표시합니다.
- 📥 **.xlsx 종합 시트 확장** — 기존 시트 구조(1~20행)는 그대로 두고 아래에 KPI 요약표(총매출·총정산·총지출·순이익·순이익률·채널 비중)·지출 대분류 11개 합계·월별 순이익률/순이익/자료 여부 표를 덧붙였습니다. `settleCellXml` 이 `{p: 소수}` 를 받아 내장 서식 `10`(`0.00%`)로 쓰고, 판매비율·순이익률 셀이 엑셀에서 `%` 로 보입니다(styles.xml `cellXfs` 4개). 네이티브 엑셀 차트는 다음 단계입니다.
- 🐞 **음수 표기** — `settleWon()` 이 `settleFmt()` 의 부호에 '-' 를 또 붙여 적자 금액이 `--4,000원` 으로 보이던 것을 고쳤습니다.
- 🏷 버전: `PO_VERSION = '1.37'`, 캐시 `pickle-office-v137` (앱 v1.24 그대로 — 웹만 업데이트, APK 빌드 없음)
- 🧪 검증: `tests/test_v137.py` **54항목 PASS**(권한·byUid·KPI·자료 없음/적자 달·11개 합계·`.xlsx` 퍼센트 서식), 회귀 `tests/test_v135.py` 62 · `tests/test_v136.py` 25 · `test_reply_flow.py` 21 · `test_reply_files.py` 23 · `test_choice_context.py` 25 · `test_search.py` 전항목 PASS, `tests/test_v137_layout.py`(Chromium 320/360 × 라이트·다크) KPI 5장·차트 12칸·자료 없음 9칸·적자 2칸·대분류 11개·오버플로 0·참여자 폼 노출/남의 줄 삭제 버튼 0 **4회 PASS**. RTDB 실제 자료로도 KPI·차트·대분류·배지를 확인했습니다(금액은 이 문서에 적지 않습니다).
- 📢 공지사항 v1.37 항목 등록 (RTDB `office/notice/-office-v137` · `office/notices/-office-v137`).

## v1.36 변경 (2026-12-14 16:30)

- 🧾 **2026년 원본 자료 입력** — `work/2026_settle_ref.xlsx`(읽기 전용)를 `openpyxl` 로 읽어 RTDB `office/settle` 에 넣었습니다. 일일상세입력 **39건**, 네이버 **44건**(6~11월), 쿠팡 **21줄**(5~11월 × 판매액·배송료·`<합계>`), 위탁 **7건**, `meta = { year: 2026 }`. 세무일정 16줄은 원본에 완료 체크가 없어 `tax_cal` 은 비어 있습니다(= 화면 전부 미완료). 실데이터는 RTDB 에만 있고 코드·문서에는 넣지 않았습니다.
- 🎯 **1원 단위 대조** — 저장값을 다시 읽어 이 파일의 계산 함수를 QuickJS 로 실행하고, 실제 Chromium 으로 정산 탭을 띄워 화면 숫자까지 원본과 맞춰 봤습니다. 1~12월 **네이버 매출·정산 · 쿠팡 매출·정산 · 지출(수수료 2항목 제외) · 수익 전부 일치**, 월별 지출 체크리스트 **46항목 × 12개월 전 셀**, 위탁 합계, `.xlsx` 내보내기 8시트(`openpyxl` 로 셀 단위 재파싱, 1,310셀 비교)도 일치. (실제 금액은 이 문서에 적지 않습니다 — 데이터는 RTDB 에만 있습니다.)
- 🐞 **혜택정산 부호 수정** — `settleNaverRow()` 의 자동 정산식이 혜택정산을 **더하고** 있었습니다(`매출 − 수수료 + 혜택 − 공제…`). 원본 엑셀은 혜택정산을 음수로 적고 빼므로, 정산금액을 비워 두면 혜택이 있는 줄은 2×혜택만큼 틀렸습니다(입력 44줄 중 18줄). 이제 `매출 − |수수료| − |혜택| − |공제| − |보류| − |월렛| − |반품안심| + 우대환급` 으로 계산해 원본 정산금액과 모든 줄이 같아지고, 부호를 음수로 넣어도 같은 값이 나옵니다.
- 📥 **.xlsx 내보내기 3건 수정** — ① 네이버 시트의 수수료·혜택·공제 열을 원본처럼 **음수**로 적어 `매출 + 수수료 + 혜택 + … = 정산금액` 이 시트 안에서 맞게 했습니다(`settleNaverSigned()`). ② 쿠팡 합계 행이 판매액·배송료·`<합계>` 를 모두 더해 매출이 두 배로 찍히던 것을 `<합계>` 행만 합산하도록 고쳤습니다. ③ 위탁의 **수령자명** 열이 늘 빈칸이던 것을 저장값으로 채우고, 입력 폼에도 「수령자명」 칸을 더했습니다.
- 🧩 **작은 보완** — 네이버 일반정산금액이 비어 있는 줄은 정산금액으로 채우고, 쿠팡은 폼으로 넣어 업체 정보가 빈 줄이 앞 줄 값을 이어 쓰게 했으며, 숫자 반올림을 2자리 → 6자리로 넓혀 판매비율이 0.46 → 0.4621 로 나옵니다.
- 📌 **참고(코드 미변경)** — 종합 시트의 「수수료」 열은 원본이 `일일상세입력` 의 수수료 기록에서, 앱은 정산서(네이버·쿠팡 시트)에서 가져와 6~10월 일부 달의 연간 값이 다릅니다. 원본의 8월 쿠팡 일일기록이 정산서와 크게 달라 웹은 정산서 기준을 유지했습니다. **수익 계산에는 영향 없음**(정산 − 지출).
- 🏷 버전: `PO_VERSION = '1.36'`, 캐시 `pickle-office-v136` (앱 v1.24 그대로 — 웹만 업데이트, APK 빌드 없음)
- 🧪 검증: `tests/test_v136.py`(혜택정산 차감·자동정산=원본·`.xlsx` 부호·수령자명·쿠팡 합계·업체정보 이어쓰기, QuickJS + `openpyxl`) **25항목 PASS**, `tests/test_v135.py` **62항목 PASS**(회귀), `tests/test_v135_layout.py`(Chromium 320/360 × 라이트·다크) **4회 PASS**.
- 📢 공지사항 v1.36 항목 등록 (RTDB `office/notice/-office-v136` · `office/notices/-office-v136`) — `ts`/`registeredAt` 는 실제 등록 시각(2026-12-14 16:30 KST).
- 🔐 `office/settle` 서버 규칙 배포 확인 — 읽기: 대장·승인 참여자, 쓰기: 대장 계정. 웹 정산 탭에서 대장 입력·참여자 조회가 바로 됩니다.

## v1.35 변경 (2026-12-14)

- 🧾 **정산(settle) 탭 신설** — `TABS`·`CHAT_TOP_TABS`·`PUBLIC_TABS` 에 `settle` 를 넣고 `view-calc` 옆에 정적 `<section id="view-settle">` 를 두었습니다. 서브뷰 5개: **종합**(연도 선택, 이번 달/연간 요약, 판매처 비율, 1~12월 표) · **일일상세입력** · **네이버** · **쿠팡** · **위탁**, 그리고 종합 아래 조회 전용 아코디언 3종(**월별 지출 체크리스트** 46항목×12개월 · **비용항목 마스터** 46항목×11대분류 · **연간 세무일정 체크리스트**).
- 📄 **빈 양식에서 시작** — `work/2026_settle_ref.xlsx`(원본 「2026년 종합」)에서 시트명·헤더·열 순서·46항목·11대분류·세무일정만 상수로 옮겼습니다(`SET_ITEMS`·`SET_CATS`·`SET_MASTER`·`SET_TAX`). 거래처명·상품명·수령자명·업체 ID·금액 같은 실데이터는 코드·화면·문서 어디에도 넣지 않았습니다.
- 🔐 **권한 분리** — 입력·수정·삭제 폼은 `state.isOwner` 일 때만 DOM 에 만듭니다(CSS 숨김 아님). 참여자 화면은 「읽기 전용」 배지 + 조회 표 + .xlsx 내려받기만. 세무일정 완료 토글도 대장만 버튼이 생깁니다.
- 💾 **저장 경로** — `office/settle/{daily,naver,coupang,wittak,tax_cal,meta}`. 서버 규칙이 아직 콘솔에 없을 수 있어 `on('value', cb, err)` 의 오류 콜백과 `catch` 로 받아 앱이 죽거나 무한 로딩되지 않게 했고, 그때는 안내 문구 + 빈 양식으로 요약·마스터·세무일정·내려받기가 그대로 동작합니다.
- 🧮 **계산식(엑셀과 동일)** — 지출 월집계 `체크리스트[항목][월] = Σ 일일.amount`, 종합 지출 = `46항목 합계 − (네이버수수료 + 쿠팡수수료)`(이중 차감 방지), 순이익 = `(네이버 정산 + 쿠팡 정산) − 지출`. 네이버 정산금액을 비우면 `매출 − 수수료 + 혜택 − 공제·보류·월렛·반품안심 + 우대환급` 으로 자동 계산하고, 쿠팡은 `정산대상액 = 매출 − 할인 − 수수료`, `최종지급 = 정산대상액 − 정산차감`, 같은 달에 `<합계>` 줄이 있으면 그 줄만 씁니다(이중 계산 방지). 위탁 매출은 종합 매출에 합산하지 않고 위탁 카드에만 표시합니다.
- 📥 **원본과 같은 .xlsx** — 외부 라이브러리 없이 무압축 STORE ZIP + XML 생성기(`settleCrc32`·`settleZip`·`settleSheetXml`·`settleXlsxBytes`). 시트 8종(`종합`·`일일상세입력`·`네이버`·`쿠팡`·`위탁`·`월별 지출 체크리스트`·`비용항목 마스터`·`연간 세무일정 체크리스트`), 텍스트는 `t="inlineStr"`, 숫자는 `<v>`, 일일 날짜는 날짜 서식(serial + `yyyy-mm-dd`). 앱 WebView 는 `AndroidBridge.saveBase64File('정산_YYYY-MM.xlsx', …)`, 브라우저는 `URL.createObjectURL` + `<a download>`. 「📋 표 복사」는 보조 버튼으로 유지.
- 🐞 **채팅방이 삭제 뒤 갱신되지 않던 문제** — ① 단건 삭제 성공 콜백이 `_live`·`_older`·`state.messages` 에서 키를 걷어내고 `chatRenderFlush()` 로 바로 다시 그립니다(`poMsgPurge`). ② `onRoomMessages` 가 창에서 사라진 키를 무조건 `_older` 로 넘기지 않고, 새 목록의 가장 오래된 키보다 **앞(작은 키)** 일 때만 밀려난 글로 보관하며 범위 안이거나 뒤면 삭제로 판정해 걷어냅니다(`poPrevDropped`). ③ 「전체 채팅 삭제」는 세 캐시와 `_badgeNewest`·`_lastMsgTs` 를 함께 비우고(`poClearRoomCache`) 다시 그립니다. ④ 방 배지는 최신 글이 지워져 워터마크보다 과거가 되면 되돌리고(`onRoomBadge` 클램프), 목록이 비면 워터마크를 지웁니다 — 잔존 `N` 없음.
- 💬 **댓글은 원글 작성자에게만(@all 제외)** — `startReply` 가 원글(대댓글이면 그 댓글) 작성자 `authorSid`/`authorName` 을 보관하고, `pushReplyTo` 가 `to`/`toSid` 를 기록합니다. 채팅방 미러 메시지도 `to: null` 대신 원글 작성자를 기록하고 본문 앞에 `@원글작성자` 를 붙입니다(글 없이 사진만 보낸 댓글은 접두어 없음). `to` 가 지정된 글·댓글은 받는 사람(`toSid`)이 나일 때만 팝업·푸시·`N` 배지·새 댓글 수에 잡히고, 방 안 목록에는 그대로 남습니다. 댓글 모드에서 ＋「답할 비서」 시트는 `@all` 대신 원글 작성자로 고정됩니다.
- 🏷 버전: `PO_VERSION = '1.35'`, 캐시 `pickle-office-v135` (앱 v1.24 그대로 — 웹만 업데이트, APK 빌드 없음)
- 🧪 검증: `tests/test_v135.py`(정산 계산식·`.xlsx` 생성 후 Python `openpyxl` 실제 파싱·삭제/댓글 로직, QuickJS) **62항목 PASS**, `tests/test_v135_layout.py`(Chromium, 320/360 × 라이트·다크 — `#view-settle` 가로 오버플로 0, `isOwner=false` 입력 폼 DOM 0·토글 버튼 0·「읽기 전용」 배지, 일일 저장 RTDB 쓰기 확인, 댓글 모드 답할 비서 고정) **4회 PASS**. 기존 회귀: `tests/test_reply_flow.py` 21 · `tests/test_reply_files.py` 23 · `tests/test_choice_context.py` 25 · `tests/test_search.py` **전항목 PASS**(v1.35 접두어 규칙에 맞춰 미러 본문 기대값 3건 갱신).
- 📢 공지사항 v1.35 항목 등록 (RTDB `office/notice/-office-v135` · `office/notices/-office-v135`) — `ts`/`registeredAt` 는 실제 등록 시각(2026-12-14 14:39 KST).

## v1.34 변경 (2026-12-14)

- 🖼 **댓글 첨부가 채팅방 최신글에도 보입니다** — 12-14 06:57 대장님이 `ai_room` 댓글(`-P8lPCOosirYvMQ2zXzm`)에 `4156.png` 를 붙여 보냈을 때, 원 댓글에는 `files` 가 저장됐지만 `postReplyLatest()` 가 채팅방 맨 아래에 올리는 미러 새 메시지에는 파일이 빠져(`files: []`) 「댓글 항상 닫기」 상태에서 사진이 보이지 않았습니다. 이제 미러 메시지에도 댓글의 첨부 payload 를 그대로 실어 보냅니다(`doSend()` 가 batch 별 payload 를 `sentPayloads` 로 모아 넘기고, `postReplyLatest(rt, base, text, files, replyKey)` 가 `files` 를 받습니다).
- 🧩 **큰 첨부는 나눠 올림** — 미러 1건의 base64 합계가 `PO_MIRROR_FILE_MAX`(11MB)를 넘으면 `poMirrorChunks()` 가 나눠 미러를 여러 건으로 올립니다(RTDB 1회 쓰기 16MB 한도 회피). 첫 미러에만 글 본문이 실리고 나머지는 첨부만 올라갑니다. 사진만 보낸 댓글은 미러 본문을 비워 「📎 파일 1개」 대신 사진만 보이게 했습니다.
- ♻️ **옛 기록 복구** — v1.33 이하에서 만들어진 `files` 없는 미러 메시지는 `msgFilesOf()` → `poReplyFilesByRef()` 가 `replyTo.replyKey` 로 원 댓글을 찾아 그 첨부를 그대로 보여 줍니다(원 댓글이 화면에 없으면 아무것도 그리지 않고 오류도 없음). 06:57 그 답장도 새로 고치면 사진이 보입니다.
- 🖼 **크게 보기 중복 제거 · 렌더 분리** — 같은 사진이 원 댓글과 미러에 두 번 있어도 `chatImageList()` 가 `data` 기준으로 한 장만 넘겨봅니다. 말풍선 첨부 그리기는 `poBubbleFiles(bub, m)` 로 분리해 미리보기 검사가 실제 코드를 그대로 씁니다.
- 🔍 **접힌 댓글로 검색 이동** (오르비아룸 검수 `-P8lQ_7gKkLoUWke3hew`) — `csShow()` 가 「화면에 있나」를 볼 때 부모 말풍선(`msg-…`)만 확인해, 댓글이 접혀 있을 때 다시 그리지 않고 부모 말풍선으로만 갔습니다. 이제 댓글 매칭은 `rpl-{key}-{replyKey}` 노드가 있어야 이동한 것으로 보고, 없으면 펼쳐서 다시 그립니다. `CS_SKIP_TAGS` 에서 `A`(와 `CS_SKIP_CLASS` 의 `rfiles`)를 빼 첨부 파일명·본문 링크 글자에도 `<mark>` 강조가 붙습니다(링크 주소·동작·`href` 는 그대로 — 미리보기 검사로 확인).
- ✅ **체크리스트 오탐 2건 보완** — ① `poReportLike()` 가 첫 줄 어느 곳의 「완료」만 봐서 `검수 완료 후 다음 작업을 골라 주세요` 같은 질문까지 보고 글로 걸렸습니다. 이제 ㉠ 첫 줄이 이미 선택·진행 요청이면 보고 글이 아니고 ㉡ 「완료·배포」가 제목 꼴(뒤가 끝·괄호·구분자)일 때만 보고 글로 봅니다. ② `poLeadOut()` 이 보고 목록 뒤 문장을 읽다가 바로 뒤에 시작하는 목록(`1.`·`①`·`[ ]`)을 만나면 거기서 끊어, 뒤 선택 목록의 요청 문구로 앞 보고 목록이 항목화되던 오탐을 없앴습니다.
- 🏷 버전: `PO_VERSION = '1.34'`, 캐시 `pickle-office-v134` (앱 v1.24 그대로 — 웹만 업데이트, APK 빌드 없음)
- 🧪 검증: `tests/test_reply_files.py` 23건 · `tests/test_reply_flow.py` 21건 · `tests/test_choice_context.py` 25건(원본 함수를 QuickJS 로 실행), `tests/test_search.py`(v1.33 회귀) **전항목 PASS**. 브라우저 미리보기 `tests/preview-reply-files.html`(320/360 × 라이트·다크) **22/22·23/23 PASS**, `tests/preview-search-reply.html` **15/15 × 4 PASS** — 미러 사진 94px·댓글 썸네일 46×46·크게 보기 중복 없음·옛 미러 복구·접힌 댓글 이동·링크 안 강조·가로 스크롤 0. 실데이터 비교(`work/v132/compare.py`): v1.33 대비 체크리스트가 **새로 뜨는 글 0건, 사라지는 글 0건**.
- 📢 공지사항 v1.34 항목 등록 (RTDB `office/notice/-office-v134` · `office/notices/-office-v134`) — `ts`/`registeredAt` 는 실제 등록 시각(2026-12-14 07:1x KST). 미래 시각을 쓰지 않습니다.

## v1.30 변경 (2026-12-10)

- 🔍 **온라인 최저가 찾기 1단계** — 마진계산기 탭 안 접이식 카드(`psHtml`/`psRequest`/`psLoad`). 상품명 120자 + 사진 1장(가로 1024px 축소, 200,000자 상한에 맞춰 195,000자 미만 JPEG), 네이버쇼핑·쿠팡·11번가 최저가순 바로가기(주소 고정 + `encodeURIComponent`), 「비서실에 조회 요청」 시 `office/priceSearch/{reqId}`(필수 `by=auth.uid`·`ts`, `query` 120자)와 사진 분리 경로 `office/priceSearchImg/{reqId}`(오르비아 규칙 배포: 승인 참여자만 읽기·쓰기, 삭제는 본인/대장, `claimedBy` 1회 선점)에 저장하고 AI 전용방에 자동 게시(사진은 방에 올리지 않음). 첨부 사진은 카드에서 「첨부 사진 보기」로 불러온다.
- 🧾 **결과 카드** — 판매처별 상품가/배송비(모르면 미확인)/총액/링크/확인 시각, 맨 위 상품가 최저·총액 최저 분리 표시, 「이 가격으로 마진계산」으로 `myPrice` 연동. 결과 입력·선점(`claimedBy`)은 승인 참여자 화면에서 가능하고, 삭제 버튼은 본인 요청(대장은 전체)에만 보인다.
- 🔢 **위탁 4칸 2+2** — ≤380px에서 `.mcsum.n4` 2열로 바꿔 320px 금액 잘림 해소(3칸 한 줄 유지).
- 🏷 버전: `PO_VERSION = '1.30'`, 캐시 `pickle-office-v130` (앱 v1.24 그대로, APK 없음). 공지 `PO_NOTICES` 최상단 내장.

## v1.29 변경 (2026-12-10)

- 🧮 **마진계산기 상단 고정 카드** — 이루비아 사용량 초과로 뮤즈가 이어받아 구현. 판매처 칩(`#mcMallNav`)과 결과 요약(`#mcSumTop` ← `mcResults()` 가 그림)을 `.mcstick` 카드로 묶어 `position:sticky; z-index:20` 으로 고정합니다. `top` 은 `mcStickTop()` 이 폰 세로모드(≤600px)에서 **탭 바 높이+18px**(탭 바 `top:6px` + 간격 12px), 그 밖에서는 `12px` 를 `--mc-top` 으로 넣고 `resize` 때도 다시 맞춥니다. 배경은 `var(--card)` 불투명이라 다크 모드에서 아래 내용이 비치지 않습니다.
- ↔️ **판매처 6칸 한 줄 가로 스크롤** — `.mcstick .mcnav` 는 `flex-wrap:nowrap; overflow-x:auto`(스크롤바 숨김, `overscroll-behavior-x:contain`, `touch-action:pan-x pan-y`). 스크롤 위치는 캡처 단계 `scroll` 리스너로 `_mcNavScroll` 에 기억해 다시 그릴 때 복원하고, 처음에는 선택된 칩이 보이게 맞춥니다.
- 🔢 **결과 3칸 한 줄(위탁 4칸)** — `mcSumHtml()` 이 칸 수만큼 `grid-template-columns:repeat(N,minmax(0,1fr))` 를 넣고, ≤380px 에서도 칸을 접지 않고 글자(12.5px)·여백만 줄입니다. 값은 `white-space:nowrap` + `tabular-nums` + 말줄임.
- 🏷 버전: `PO_VERSION = '1.29'`, 캐시 `pickle-office-v129` (안드로이드 `versionCode 23` / `versionName "1.24"` 그대로 — 웹만 업데이트, APK 빌드 없음)
- 📢 공지사항 v1.29 항목은 `PO_NOTICES` 최상단에 내장 등록(`ts`/`registeredAt` 실제 시각). RTDB `office/notice` 등록은 합동 검증 때 확인 필요.

## v1.28 변경 (2026-12-10)

- ✏️ **AI비서 카드 닉네임 변경 (이름 전용 창)** — `astOpenEdit()` 이 카드 종류에 따라 창을 나눕니다. ① 대장님 카드(`astIsOwnerCard`)는 기존처럼 이름만. ② **AI비서 카드(`a.kind !== 'human'`, 예: 오르비아·이루비아·오르비아룸·뮤즈)는 `astOpenEditNameOnly(id, a, 'ai')`** 로 열려 **이름·이모지·표시 색·정렬 순서**만 바꿉니다. 지위·구분(`kind`)·삭제는 창에 아예 없어, 실수로 '참여자'로 바뀌어 `aiMember` 가 꺼지거나 지위가 내려가는 일이 없습니다. 저장은 새 함수 `astSaveAiCard()` 가 **바뀐 항목만 `update`** 하고(카드를 통째로 덮어쓰지 않음), 서버 반영 즉시 이 기기 상태·참여인원 목록·말풍선을 다시 그립니다. ③ 사람 참여자 카드는 기존 전체 수정 창 그대로입니다.
- 👑 **대장님 카드 판별 정리** — `astLeadCardOf(a)` 하나로 모았습니다. 지위 `대장` 또는 `👑` 이면서, 이메일 해시가 붙은 카드라면 **대장님 이메일 해시(`OWNER_EMAIL_HASH`)일 때만** 대장님 카드로 봅니다. 다른 참여자 카드에 👑 가 붙어도 대장님 카드로 잡지 않아, 일반·비서 카드의 ✏️·✕ 가 불필요하게 잠기지 않습니다. `astIsProtected`(수정·삭제 보호)와 `astIsOwnerCard`(이름만 수정)는 이 판별 + 대장님/내 신분(uid·이메일 해시)으로만 결정됩니다.
- 🔗 **발신 sid ↔ 카드 연결 보강** — `astBySid()` 가 ① 카드에 적힌 `a.sid` → ② 카드 열쇠(`__key`) → ③ 카드의 신분 목록(`uids`) 순으로 찾고, 없으면 별칭표 `AST_SID_ALIAS`(`orbiarum ↔ a1796302308787`, `orbia ↔ orvia`, `iruvia ↔ iruvia`, `a1796308787 → a1796302308787`)로 한 번 더 찾습니다. 대회의실에 `sid: orbia`·`orbiarum` 으로 쌓인 과거 글이 카드와 이어집니다.
- 💬 **말풍선 이름은 카드의 최신 이름 우선** — `renderChat()` 의 `mName` 을 `(meta && meta.name) || m.name` 순으로 바꿨습니다(`meta = astBySid(m.sid) || astBySid 대장님이면 astOwnerCard() || astByName(m.name)`). 닉네임을 바꾸면 **지난 말풍선과 새 말풍선이 모두 새 이름**으로 보입니다. 대장님 발신(`sid: me`·`sangho`)은 `astOwnerCard()`(대장님 신분 카드 → 이메일 해시 카드 → 지금 닉네임과 같은 카드 순)로 찾아, 예전 별명('상호')으로 보낸 글도 지금 닉네임으로 보입니다. **답장 인용 카드(`replyQuoteCard`)의 `replyTo.name` 은 저장된 원문 그대로** 두어 기록을 보존합니다. 프로필 창·메시지 메뉴·본문 선택 창의 이름도 같은 규칙을 씁니다.
- 🧮 **탭 이름 「마진」 → 「마진계산기」** — `TABS`·`CHAT_TOP_TABS` 의 `label` 을 바꾸고, 좁은 화면에서 끊을 자리를 `brk`(제로폭 공백)로 지정했습니다. 탭 글자에만 `white-space:normal; word-break:keep-all; overflow-wrap:break-word; line-height:1.15` 를 주어 **320px 에서 '마진'/'계산기'·'참여'/'인원' 두 줄, 360·384px 에서 '마진'/'계산기' 두 줄**로 갈라지고 옆 칸 글자와 겹치지 않습니다(실측: 모든 폭에서 글자 침범·버튼 밖 넘침 0). PC(1024px)·가로모드(844×390)는 한 줄 그대로입니다.
- 🧾 **원가정보 모든 쇼핑몰 공통** — 공통 필드 `MC_SHARED_KEYS = ['cost','ship','pt','mat','real','target','biz']` 를 쇼핑몰별 저장소(`mc:v123:<cat>:<mall>`)에서 분리해 **위탁/사입 각 1벌 `mc:v123:shared:<cat>`** 에 저장·로드합니다(`mcSharedRead`·`mcSharedWrite`). `mcLoad()` 는 몰별 값을 읽은 뒤 **공통값으로 덮어써**, 어느 몰에서 고쳐도 같은 `cat` 의 모든 쇼핑몰(스마트스토어·쿠팡·11번가·토스·로켓·테무)에 즉시 같게 보입니다. 테무 전용(`markup`·`retailVat`·`freeShip`·`qty`·`base`)·로켓 전용(`size`·`promo`·`apparel`·`inbound`·`inout`·`deliv`·`len`·`wid`·`hgt`·`days`·`retRate`·`retFee`)·토스 쿠폰(`coupon`)·`myPrice` 는 지금처럼 몰별로 남깁니다.
- 🗂 **기존 값 보존 마이그레이션(`mcSharedMigrate`)** — 처음 한 번만: ① 기존 `mc:v123:*` 몰별 값을 **`mc:v123:backup:v127` 에 통째로 백업**하고 ② `mc:last` 가 기억하는 최근 몰(값이 없으면 `smartstore`, 그것도 없으면 기본값 0)의 원가정보를 그 `cat` 의 공통값으로 승계합니다. 완료 표시 `mc:v123:shared:done` 을 두어 다시 승계하지 않으므로, 「입력값 초기화」 뒤에 옛 값이 되살아나지 않습니다.
- 🧹 **「입력값 초기화」 보완** — 현재 몰의 `mc:v123:<cat>:<mall>` 을 지우고, **그 `cat` 의 공통 원가정보(`mc:v123:shared:<cat>`)는 처음 상태(0원·간이과세자·목표 없음)로 되돌립니다**. 키를 비우는 대신 기본값을 넣어, 방문하지 않아 옛 값이 남아 있던 다른 몰에도 0원이 보입니다(초기화 뒤 옛 값이 되살아나지 않음 — 실측). 몰/위탁·사입을 바꿀 때는 바꾸기 전 값을 `mcSave()` 로 먼저 저장해(디바운스 260ms 대기 중이던 입력도) 잃지 않게 했습니다.
- 💡 **안내문 1줄** — `2. 원가 정보` 제목 아래에 `여기 넣은 원가는 모든 쇼핑몰에 함께 적용돼요` 를 넣었습니다.
- 🔢 **원 단위 천단위 콤마** — `mcRow()` 가 원 단위 칸(`data-won="1"`, %·개·cm·일 제외)의 초기 값을 `1,234,567` 로 그리고, `input` 이벤트에서 입력 중에도 콤마를 다시 끼웁니다. 콤마로 커서가 끝으로 튀지 않게 **커서 앞 숫자 개수를 세어 되돌리고**(`setSelectionRange`), 계산·저장은 기존처럼 콤마를 뺀 순수 숫자(`mcSt[k]`)로 합니다. `%`(`inputmode=decimal`) 칸은 소수점 입력을 방해하지 않게 그대로 뒀습니다.
- 🏷 **버전 표기 자동 연동** — 하단 문구(`설정 · 메모 · 체험단`)·둘러보기 하단·상단 배지·공지 배지의 버전 글자를 `data-pover` 로 표시하고 `poPaintVersion()` 이 **`PO_VERSION` 하나로** 그립니다. v1.27 까지 설정 하단에 굳어 있던 `v1.25` 같은 어긋남이 없어집니다.
- 🏷 버전: `PO_VERSION = '1.28'`, 캐시 `pickle-office-v128` (안드로이드 `versionCode 23` / `versionName "1.24"` 그대로 — 웹만 업데이트, APK 빌드 없음)
- 📢 공지사항 v1.28 항목 등록 (RTDB `office/notice/-office-v128` · `office/notices/-office-v128`) — `ts`/`registeredAt` 는 **실제 등록 시각**(`int(time.time()*1000)`, 2026-12-10 14:5x KST). 미래 시각을 쓰지 않습니다.
- 🧪 검증: 모의 하네스(`/workspace/v128-test/`)에서 Playwright 로 ① 과거·신규 말풍선 이름 즉시 반영(답장 인용은 원문 유지)·AI 카드 수정 창에 지위/구분 없음·저장 payload 가 이름만·대장님/사람 카드 경로 유지 ② 320/360/384px 탭 글자 침범·버튼 밖 넘침 0(마진계산기 2줄)과 회의실 상단 탭 ③ 쇼핑몰 전환 시 원가 공통 유지·초기화·사입 분리·백업 키 생성 ④ 콤마 표시·커서 보정·계산 정확 ⑤ 설정 하단 v1.28 — **전항목 PASS**, JS 오류 0. 규칙 회귀 `work/rules-test-v127.py` **18/19**(실패 1건은 v1.27 기록대로 `office/approved` 목록 전체 읽기 401 — 규칙·코드 변경 없음, 알려진 사항).

## v1.27 변경 (2026-12-10)

- 🏷 **기기 목록 「별칭」 세로 글자 깨짐 수정** — `.setdev` 가 한 줄 `display:flex` 인데 별칭 입력 폼(`.setdev-alias`)을 `row.appendChild(wrap)` 로 같은 줄에 붙여 왼쪽 기기 설명(`.sd-b`)이 찌그러졌습니다. `.setdev{flex-wrap:wrap}` + 입력 폼에 `flex:1 0 100%`(클래스 `setdev-alias sd-alias`)를 주어 **별칭 입력 줄이 기기 설명 아래 별도 줄로 내려가게** 고쳤고, `.sd-b` 는 `flex:1 1 120px;word-break:break-word` 로 좁은 화면에서도 안전하게 했습니다. 차단된 기기(「차단 해제」 포함)와 일반 기기 모두 320/360/384px 라이트·다크에서 세로 깨짐·가로 넘침 0.
- 🧪 **오피스 맵 체험단 카드 하단 3줄 목록 삭제** — `#mbRecent` 요소와 `renderMapTrials()` 안의 렌더링 코드, 미사용 `.mapbar .mb-recent`·`.mbr` 스타일을 정리했습니다. 숫자 4개 배지(`mbOn`·`mbSoon`·`mbWin`·`mbDone`)와 🧪 체험단 탭·`office/trials` 서버 데이터(25건)는 그대로입니다.
- ✏️ **대장님 참여인원 닉네임 변경 보완** — ① `astSaveEdit()` 의 승인 기록 동기화 대상을 **카드에 적힌 신분(`uids`) 전부 + 같은 이메일(`maskedEmail`) + 같은 `emailHash`** 로 넓혔습니다(이메일이 가려진 카드도 `office/approved/$uid/name` 갱신). ② 대장님 카드는 `astIsProtected()` 로 ✏️ 자체가 막혀 있어 닉네임을 바꿀 수 없던 것을, **이름만 바꾸는 전용 창**(`astOpenEditNameOnly`, 지위·구분은 잠금)으로 열리게 했습니다. ③ 대장님 이름 저장을 `poSyncOwnerName()` 하나로 모아 **기기 닉네임 · `office/ownerNick` · 참여인원 카드(`office/assistants/<대장 카드>/name`) · 승인 기록(`office/approved/<대장 신분>/name`, `isOwner`·대장 이메일 해시·내 신분만) · `office/approvedEmails/<대장 해시>/name`** 을 함께 맞춥니다(프로필 창의 닉네임 저장도 같은 함수 사용). ④ 삭제(✕)는 대장님 카드에서 계속 숨김.
- 🛡 **RTDB 규칙 — 점검에서 나온 실제 원인** — `office/approved` 에는 `$uid` 단위 `.read` 만 있어 **목록 전체 읽기(`office/approved.json`)는 대장님도 401** 입니다(실측). 그래서 v1.26 까지 `astSaveEdit()`·`poSyncOwnerName()` 이 `poOnce('office/approved')` 로 목록을 읽던 부분은 늘 실패해 `try/catch` 로 조용히 넘어갔고, **승인 기록 이름은 실제로 바뀌지 않았습니다**. v1.27 은 목록 읽기를 버리고 **카드의 `uids` 를 하나씩 읽어(`office/approved/<uid>`, 대장님은 200) 그 기록만 갱신**합니다. 규칙 파일은 변경 없음(`work/rules-v126.json` 유지). 회귀 테스트 `work/rules-test-v127.py` **19/19**(대장 카드·승인기록·approvedEmails·ownerNick 쓰기 200 + 실제 반영 확인, 일반 참여자 같은 쓰기 401, `ownerNick` 이름 없는 저장 401).
- ℹ️ 남은 참고: `astRunDupCleanup()` 의 `office/approved`·`office/approvedEmails` 목록 읽기도 같은 이유로 401 이지만 `try/catch` 로 넘어가고, 카드의 `emailHash` 로 대표를 정하므로 동작합니다(가려진 이메일만 있는 옛 카드는 해시를 못 찾음).
- 🏷 버전: `PO_VERSION = '1.27'`, 캐시 `pickle-office-v127` (안드로이드 `versionCode 23` / `versionName "1.24"` 그대로 — 웹만 업데이트, APK 빌드 없음)
- 📢 공지사항 v1.27 항목 등록 (RTDB `office/notice/-office-v127` · `office/notices/-office-v127`) — `ts`/`registeredAt` 는 **실제 등록 시각**(`int(time.time()*1000)`, 2026-12-10 14:0x KST). 미래 시각을 쓰지 않습니다.
- 🧪 검증: Playwright 로 320/360/384px 라이트·다크에서 별칭 입력 줄 분리·가로 넘침 0·JS 오류 0, 오피스맵 체험단 카드에 `#mbRecent` 없음, 참여인원 닉네임 수정(다른 참여자·대장님) 모달·저장 경로·참여인원 목록/말풍선 반영, 라이브 HTTP 200·공지 최상단 NEW 확인.

## v1.26 변경 (2026-12-10)

- 👤 **사람 1명 = 카드 1장 (이메일 해시 기준)** — 카드 열쇠를 `auth.uid` 에서 `emailHash` 로 통일했습니다. `ensureSelfAssistant()` 는 `office/assistants` 전체를 한 번 읽어 ① 이메일 해시 열쇠 카드 → ② 내 신분(uid) 열쇠 카드 → ③ 카드에 적힌 `emailHash` → ④ 카드의 `uids[uid]` → ⑤ `maskedEmail` 순으로 내 카드를 찾고, **찾으면 새 카드를 만들지 않고 그 카드에 `uids[uid] = true` 만 잇습니다**. 카드가 한 장도 없을 때만 `emailHash` 열쇠로 한 장 만듭니다. 남의 신분 열쇠에만 남은 옛 카드는 서버 권한상 고치지 않고 그대로 둡니다(화면은 1장으로 묶어 표시).
- 🧩 **화면·@지목·인원수도 1명 1장** — `astIdentityOf()`(이메일 해시 우선, 옛 카드는 가린 이메일)·`astDisplayList()` 가 같은 사람 카드를 대표 1장으로 묶고(대장 카드·현재 세션 카드·이메일 해시 카드 우선, `astCardScore`), `astBySid()` 는 말풍선 발신자의 신분이 `uids` 에 적힌 카드를 찾습니다(새 신분으로 들어와도 이름·아바타 유지). `mentionCandidates()`·`teamSub (N명)`·`senderList()`·`countInRoom/countActive` 도 같은 목록을 씁니다. `astIsMine()`/`astFindMine()` 로 내 카드를 찾아 닉네임 변경·탈퇴도 그 카드에 반영합니다.
- 🧹 **「중복 카드 정리」 버튼(대장님 전용)** — 참여인원 탭 상단에 여분 카드 장수와 함께 표시됩니다. `askConfirm` 확인 1회 뒤 `astRunDupCleanup()` 이 같은 이메일 묶음마다 대표 1장을 고르고(이메일 해시 카드 → 현재 세션 카드 → 대장 카드 → 자동 생성이 아닌 이름·많이 쓰인 이름 → 정렬 순서, `astRepOf()`), `office/approvedEmails`·`office/approved` 에서 이메일 해시를 찾아 **대표를 `emailHash` 열쇠 카드로 합치고(신분 `uids` 이관)** 나머지 여분 카드를 지웁니다. 대장 카드·지금 쓰는 카드·대장님 이메일 해시 카드는 절대 지우지 않습니다(`astIsProtected`).
- 🛡 **RTDB 규칙 v1.26 — `approved/$uid` 자기 삭제 차단** — 자기가 `approved/$uid` 를 지운 뒤 다시 만들면서 `!data.child('emailHash').exists()` 조건을 타 다른 사람의 이메일 해시를 차지하는 우회를 막기 위해, 일반 참여자의 `approved/$uid` 삭제(`auth.uid == $uid && newData.val() == null`)를 규칙에서 제거했습니다(삭제는 대장만). 클라이언트 `doLeave()` 는 삭제 실패를 무시하고 기기 저장만 지웁니다.
- 🛡 **RTDB 규칙 v1.26 (`office/assistants` 축소)** — 목록 전체 `.write`(승인된 참여자 전원)를 없애고 `$cardId` 단위로 좁혔습니다. 대장(`auth.token.email` 또는 `isOwner`)은 전체 쓰기/삭제, 일반 참여자·AI비서는 **자기 이메일 해시 카드(`$cardId == root.child('office/approved/' + auth.uid + '/emailHash').val()`) 또는 자기 신분 카드(`$cardId == auth.uid`)** 에만 쓰기 허용. 남의 카드 수정·삭제와 `assistants` 전체 노드 삭제(대장 제외)는 차단하고, 비대장이 `role: '대장'`·`emoji: '👑'` 로 스스로 승격하는 것도 `.validate` 로 막습니다. v1.24 규칙(`approved` 자가 승격 차단, `ai_room` 권한, 방 전체 삭제 차단 등)은 그대로 유지.
- ✅ **승인 처리 보완** — 입장 승인 시에도 카드를 `emailHash` 열쇠로 만들고, 같은 이메일 카드가 이미 있으면 새로 만들지 않고 신분만 잇습니다. `office/approvedEmails/$hash` 는 `set` 대신 `update` 로 써서 기존 표시 정보·`aiMember` 를 덮지 않습니다.
- 🏷 버전: `PO_VERSION = '1.26'`, 캐시 `pickle-office-v126` (안드로이드 `versionCode 23` / `versionName "1.24"` 그대로 — 웹만 업데이트, APK 빌드 없음)
- 📢 공지사항 v1.26 항목 등록 (RTDB `office/notice/-office-v126` · `office/notices/-office-v126`) — `ts`/`registeredAt` 는 **실제 등록 시각**(`1796875…`, 2026-12-10 13:0x KST)으로 넣었습니다. 미래 시각을 쓰지 않습니다.
- 🕒 **공지 정렬 클램프(`allNotices()`)** — 그동안 v1.24·v1.25 공지가 미래 시각(`1796970000000`·`1796980000000`)으로 등록돼 있어, 현재 시각으로 등록한 새 공지가 아래로 밀릴 수 있었습니다. 정렬 키를 `Math.min(noticeWhenMs(n), Date.now())` 로 잘라 미래값이 현재를 넘지 못하게 하고(같은 시각이면 버전 내림차순), 기존 값도 실제 등록 시각으로 정정했습니다(RTDB `-office-v125` → `1796874726085`, 내장 `v1.23`·`v1.24`·`v1.25` → 실제 시각).
- 🧪 검증: Playwright 로 새 세션 재입장 시 카드가 늘지 않고 1장 유지·말풍선 이름 표시, 중복 카드 정리 버튼 동작(모의 DB), 320/360/384dp 라이트·다크 가로 넘침 0·JS 오류 0, 라이브 HTTP 200·공지 최상단 NEW 확인.

## v1.25 변경 (2026-12-10)

- 🧮 **마진계산기 사업자구분 부가세율** — `mcBind()` 의 `[data-seg]` 클릭 처리에서 `k === 'biz'` 일 때도 `#mcVatRateVal`(적용 부가세율 값)을 그 자리에서 다시 씁니다(`POCalc.vatRate(v)`). 간이 1.50% · 일반 9.09% · 면세 0.00% 로 즉시 전환. 힌트 문구는 `국가 고정값` → `선택에 따라 자동`.
- 🧾 **계산결과 2단 분리** — `#mcRes` 하나를 `#mcResMain`(① 계산 결과·권장 판매가)과 `#mcResMy`(② 내 판매가 결과)로 나눴습니다. 화면 순서는 `원가·수수료 입력 → ① → 내 판매가로 확인(입력칸 고정, `mcMyPriceHtml()`) → ②`. 입력 이벤트는 두 결과 영역만 다시 그리므로 내 판매가 입력칸의 포커스가 끊기지 않습니다. `localStorage` 키 `mc:v123:<cat>:<mall>` 는 그대로.
- 🛍 **테무 내 판매가 결과** — `POCalc.temuCheck(v, price)` 추가: 고객 표시가격에서 기본 가격을 역산(`cei(price/((1+가산율)(1+부가세율)))` 및 ±1·+2원 후보 중 소매가격이 가장 가까운 값)해 `temuAt()` 으로 정산예정금액·부가세·순이익을 내고, `목표 대비`·`판정`까지 다른 몰과 같은 형식으로 `#mcResMy` 에 출력합니다.
- 🤖 **참여인원 `aiMember` 저장 보완** — `astSaveEdit()` 이 승인 기록(`office/approved`, `office/approvedEmails`)을 먼저 읽어 `kind === 'ai'` 인데 `aiMember !== true`(또는 `human` 인데 `true`)인 기록을 찾고, 이름·지위 변경이 없어도 「바뀐 항목이 없어요」로 건너뛰지 않고 `aiMember` 만 채워 저장합니다.
- 🏷 버전: `PO_VERSION = '1.25'`, 캐시 `pickle-office-v125` (안드로이드 `versionCode 23` / `versionName "1.24"` 그대로 — 웹만 업데이트)
- 💬 **채팅 읽던 위치 고정** — `chatNearBottom()`/`chatAnchorOf()`/`chatAnchorBack()`/`chatKeepScroll()`/`chatRenderKeepPos()` 추가. `onRoomMessages()` 가 다시 그리기 전 화면 맨 위 말풍선(`msg-<key>`)을 기준점으로 잡고, 맨 아래(48px 이내)일 때만 `scrollChat()` 으로 따라 내려가며, 과거를 읽는 중이면 기준 말풍선이 화면 같은 자리에 오도록 `scrollTop` 을 맞춥니다(복원 중에는 `chatSetTop()` 이 `scroll-behavior` 를 `auto` 로 잠깐 바꿔 smooth 애니메이션을 끕니다). 참여인원·권한 갱신처럼 다시 그리는 경로는 `chatRenderKeepPos()` 로 같은 복원을 씁니다.
- 🔕 **읽는 중 읽음 보류 · ↓ 새 글 N** — 위로 올려 읽는 동안에는 `markRoomSeen()` 을 부르지 않고, `chatNewCount()`/`chatUpdateScrollBtn()` 이 하단 ↓ 버튼을 「↓ 새 글 N」 알약으로 바꿔 계속 보이게 합니다. `bindUnreadScroll()` 이 맨 아래에 닿으면 그때 읽음 처리하고 버튼을 원래 「↓」 로 되돌립니다.
- 📷 **말풍선 사진 한 줄** — `.fimgs`(및 `.rfiles`)를 `flex-wrap:nowrap` + `overflow-x:auto` + `overscroll-behavior-x:contain` 로 바꿔 3장 이상도 한 줄에 이어지고, 사진 영역만 옆으로 밀립니다(320px 페이지 가로 넘침 0).
- 📢 공지사항 v1.25 항목 등록 (RTDB `office/notice/-office-v125` · `office/notices/-office-v125`, `ts`·`registeredAt` = `1796980000000` — 라이브 v1.24 의 `1796970000000` 보다 크게 잡아 최상단·NEW 유지)
- 📱 **이번 버전은 웹만 업데이트** — 대장님 지시("웹만 업데이트하고 어플은 추가 지시가 있을 때 제작")에 따라 `build-apk.yml` 을 돌리지 않고 `android/**` 는 건드리지 않았습니다(`versionCode 23`/`versionName "1.24"` 그대로 — 앱에서도 같은 웹 화면이 열립니다). 공지에는 APK 버튼을 넣지 않고 「앱은 v1.24 그대로 · 다음 앱 빌드는 대장님 지시 때」로 안내합니다.
- 🧪 검증: 320/360/384dp 라이트·다크에서 마진계산기 사업자구분 전환·분리된 결과 2장·테무 내 판매가 결과·참여인원 수정 모달 캡처, 가로 넘침 0·콘솔 오류 0.

## v1.24 변경 (2026-12-10)

- 🏢 **참여인원 정보 수정 (`buildAstCard`)** — 대장님 화면의 각 카드에 「✏️ 수정」. 이름·이모지·구분(🤖 AI비서/👤 참여자)·지위·표시 색상·정렬 순서를 바꾸고, 같은 `maskedEmail` 카드(예: 뮤즈님 2장)·`office/approved/$id`·`office/approvedEmails/$emailHash` 세 곳을 함께 맞춥니다. 통째 `set` 없이 바뀐 항목만 `update`. 대장 카드(지위 `대장`·👑·내 uid)는 수정·삭제 버튼을 숨겨 권한이 내려가거나 삭제되지 않게 보호합니다. 구분을 AI비서로 바꾸면 `aiMember: true`(참여자로 바꾸면 `false`)를 승인 기록에 저장하고, `assistants/$id/kind` 는 화면 표시·`@지목`용으로만 씁니다.
- 🤖 **작업실(ai_room) 개방** — 로그인 후 `approved/$uid/aiMember` 를 확인해 `state.isOwner || state.isAiMember` 이면 방 칩·방 목록·읽기/새 글/새 댓글이 열립니다(설정·승인·기기관리·강제 로그아웃은 계속 `state.isOwner`). 대장이 구분을 바꾸면 `approved/$uid` 실시간 리스너가 다시 로그인 없이 바로 반영합니다.
- 🛡 **RTDB 규칙 v1.24** — ① `approved/$uid` 자기 쓰기에 `aiMember` 자가 승격 차단(기존 값이 `true` 일 때만 유지 허용) ② `messages/$room` 방 전체 쓰기(삭제)는 대장만 ③ `messages/ai_room` 읽기는 대장 + `approvedEmails/<emailHash>/aiMember == true` ④ `$mid` 쓰기는 AI비서에게 `!data.exists()`(새 글)만, 기존 글 수정·삭제는 대장만 ⑤ `replies/$rid` 도 AI비서는 새 댓글만.
- 🧮 **마진계산기 스와이프** — `#view-calc`·`#mcWrap` 의 `data-noswipe` 제거(입력·버튼·가로 스크롤 영역은 `swipeSkip()` 이 그대로 막음).
- 🧪 **체험단 미당첨 정리** — `trPurgeExpired()` 가 `office/trials` 첫 스냅숏 전에 돌아 `_trPurged` 로 잠기던 버그 수정(`_trLoaded` 게이트 + 스냅숏마다 재시도). `미당첨` + 발표일+1일 경과 건만 삭제.
- 💬 **댓글 항상 닫기 정상화** — `po_replies_always_close`('1'=항상 닫기, 기본) 신설, 기존 `po_replies_open` 에서 1회 마이그레이션. 스위치 라벨·동작 일치, `startReply()` 의 강제 펼침 제거.
- 🎨 **기기 목록 버튼 테마** — `.setdevs .sd-tools button` → `.sd-tools button` (도구 버튼은 `.setdevs` 밖에 있어 선택자가 빗나갔음).
- 🃏 **브리핑 카드** — `.po-lt`·`.po-bc`·`.po-wsum`·`.po-cb`·`.po-amt` 를 2줄 클램프 + 탭 펼침(`.po-x`), `.po-chip` 은 자연 줄바꿈. 기본 노출 3행(`poRowsHtml`), 2단/1단·7일 날씨는 카드 폭 기준(container query + 480px 미디어 쿼리). 날씨의 `pm10`·`pm25`·`air` 표시.
- 🏷 버전: `PO_VERSION = '1.24'`, 캐시 `pickle-office-v124`, `versionCode 23` / `versionName "1.24"`

## v1.22 변경 (2026-12-09)

- 🔑 **설정 → 「대장 입장번호 변경」(대장 전용)**
  - `PO_SETTINGS` 에 `ownerOnly: true` 항목(`ownerpin`)을 추가했습니다. `renderSettings()` 가 대장이 아닌 세션에서 걸러 내므로 일반 참여자 화면에는 카드 자체가 그려지지 않습니다(`poSettingOwnerPin()` 도 `state.isOwner` 가 아니면 즉시 return).
  - 입력 3칸(현재·새·새 확인) + [입장번호 변경] + 상태 안내(`.setmsg` ok/err/info). 빈 값·새 번호 8자 미만·확인 불일치를 먼저 거릅니다.
  - 절차: ① 입력한 현재 번호의 SHA-256 을 `office/ownerVerify/$uid` 에 `set()` → 서버 규칙 `.validate`(`ownerVerify/$uid/h == ownerGate/pinHash`)가 대조, 실패는 `PERMISSION_DENIED` → 「현재 입장번호가 올바르지 않습니다.」 ② 새 해시를 `office/ownerGate/pinHash` 에 `set()` ③ `office/ownerGate/updatedAt` 에 서버 시각 기록 ④ `office/ownerVerify/$uid` 를 새 해시로 갱신(이 기기 세션 일치).
  - 대입 방지: 연속 5회 틀리면 이 기기에서 60초 잠금(`po_pin_lock`). 남은 횟수를 안내합니다. 입장 화면(대장 인증번호)에도 같은 잠금을 걸었습니다.
  - 세션 재인증 게이트: `poOwnerGateCheck()` 가 `ownerGate/updatedAt` 과 이 기기의 `ownerVerify/$uid/ts` 를 비교해, 번호가 바뀐 뒤 다른 기기의 대장 세션을 `showBrowse()` 로 내립니다(마운트 직후·화면 복귀·5분 주기). 아직 한 번도 안 바뀐 기존 기기는 그대로 둡니다.
- 🛡 **보안 보완 4건**(오르비아룸 전달)
  1. 새 입장번호 최소 8자(기존 `4620-8804` 는 9자로 호환) · 5회 실패 60초 잠금 · 다른 기기 재인증.
  2. 입장 승인 화면의 드롭다운 기본값을 항상 일반 직책(`사원`)으로 고정 — 신청자의 `roleHint` 가 `대장` 이어도 자동 선택하지 않습니다(대장 승계는 대장님이 직접 고를 때만).
  3. 대장 이메일로 일반 참여자 우회 입장 차단 — 클라이언트(`enterOffice()` 가 대장 이메일 해시 + `isOwner != true` 기록을 거절)와 RTDB 규칙(`office/approved/$uid` 의 참여자 분기에 `approvedEmails/<hash>/isOwner != true` 조건 추가) 양쪽.
  4. 새 기기 입장 시 저장된 직책 복원 — `resolveStoredRole()` 이 `approved/$uid/role` → 참여인원 `assistants` 명단의 같은 마스킹 이메일 직책(다수, 기본값 `사원` 제외) 순으로 되살립니다.
- 🗄 **RTDB 규칙 변경(배포 완료)** — `office/ownerGate/updatedAt`(`.read`: 승인자/대장, `.write`: 대장, `.validate`: `newData.isNumber()`) 추가 + `office/approved/$uid` 참여자 분기에 `approvedEmails/<emailHash>/isOwner != true` 조건 추가. 그 밖의 규칙은 그대로입니다.
- 🏷 버전 표기: `PO_VERSION = '1.22'`, 서비스워커 캐시 `pickle-office-v122`, 안드로이드 `versionCode 21` / `versionName "1.22"`
- 📢 공지사항 v1.22 항목 등록 (RTDB `office/notice/-office-v122` · `office/notices/-office-v122`) · APK: `app/HO그룹_총괄비서실_v1.22.apk` (29,368B)
- 🧪 검증: 320/360/384/PC 설정 화면 스크린샷, 일반 참여자 설정에 카드 없음, 오답 5회 잠금, 변경→원복(`4620-8804`), 다른 기기 세션 내림, 승인 드롭다운 기본값, 새 기기 직책 복원, 대장 이메일 해시 참여자 기록 쓰기 401.

## v1.20 변경 (2026-12-09)

- 🃏 **브리핑 리치 카드** (지시: 아침·밤 브리핑을 채팅방 카드로 · 시안 `work/briefing-v120/design2.html` [시안 2])
  - 메시지 본문에 `<!--PO_BRIEFING_V1-->{...JSON...}<!--/PO_BRIEFING_V1-->` 한 덩이가 있으면 그 자리에 카드로 그립니다. 앞뒤에 일반 글자가 있어도 됩니다.
  - 마커가 없거나 JSON이 깨졌거나 `v`가 1이 아니면 **아무 일도 하지 않고** 지금처럼 일반 텍스트로 보입니다(오탐 없음). 카드 한 칸이 깨져도 채팅 전체는 멈추지 않고, 카드 전체가 실패하면 일반 텍스트로 폴백합니다.
  - 카드에 들어가는 모든 값은 `esc()`를 거칩니다(제목·날씨·주문번호·메일 제목·태그·시간·금액). 막대 색은 `#RRGGBB`만 허용하고 아니면 기본색을 씁니다.
  - 섹션 4종: `weather`(일주일 날씨·오늘 강조), `store`(도매신·쿠팡윙 2단 + 칩), `mail`/`list`(태그·제목·시간 한 줄 행), `schedule`(일정 행 + 업무 비중 막대).
  - 배너는 `theme: "morning"` 그린 그라데이션, `theme: "night"` 딥네이비 그라데이션. 카드 바탕·글자는 기존 라이트/다크 토큰(`var(--card2)`, `var(--line)`, `var(--ink)`…)을 따릅니다.
  - 좁은 말풍선(320=226px · 360=259px · 384=279px) 대응: 히어로 제목 `clamp(15px,4.6vw,19px)`, 7일 날씨는 `>360px` 7열 / `<=360px` 4열 2줄, 2단 칸은 `<=360px`에서 1단, 주문번호·온도·금액은 `nowrap`+`tabular-nums`.
  - `renderChat()`마다 카드 HTML을 다시 조립하지 않도록 `메시지 키|ts|수정여부` 메모리 캐시(최대 240장)를 둡니다.
  - 복사·미리보기·본문 선택에는 마커/JSON 대신 읽을 수 있는 글자(`poPlainText`)로 바뀝니다.
- 💬 **말풍선 아래 인라인 댓글 영역 비노출**
  - `💬 댓글 N개 / 접기` 토글과 `.mreplies` 인라인 댓글 상자를 화면에서 숨깁니다(`display:none`). `↩ 댓글` 버튼과 1초 길게 누르기 답장 메뉴는 그대로입니다.
  - 답장은 말풍선 안쪽 상단 인용(`.bq`)으로만 보입니다. `/replies.json` 저장·`replyTo` 미러 규칙은 건드리지 않았습니다.
  - 검색 → 댓글 이동(`jumpToMessage`)은 DOM을 유지한 채 그 댓글 상자만 예외로 펼칩니다(`.mreplies.po-rshow`, `#rpl-…` 점프 유지).
- 🏷 버전 표기: `PO_VERSION = '1.20'`, 서비스워커 캐시 `pickle-office-v120`, 안드로이드 `versionCode 19` / `versionName "1.20"`
- 📢 공지사항 v1.20 항목 등록 (RTDB `office/notice/-office-v120` · `office/notices/-office-v120`) · APK: `app/HO그룹_총괄비서실_v1.20.apk`
- 🔑 **서명**: 디버그 키스토어로 서명합니다(빌드마다 인증서가 달라짐). 덮어쓰기 설치가 실패하면 기존 앱을 삭제한 뒤 설치해야 합니다.

## v1.19 변경 (2026-12-09)

- 💬 **답장 인용 영역을 말풍선 안쪽으로** (지시: 대회의실 2026-12-08 · 참고 이미지 `downloads/office-comment-ref-20261208-0.png`)
  - 최신글로 올라온 답장에 붙던 `.qcard`(말풍선 바깥 위 카드)를 없애고, `.bubble` 안쪽 최상단에 인용 영역(`.bq`)을 그립니다.
  - 구성: ① `{원글 작성자}에게 답장`(작성자는 `r.parent || r.name || '비서'`) ② 원글 1줄 미리보기(`white-space: nowrap; overflow: hidden; text-overflow: ellipsis`) ③ 얇은 가로 구분선(`1px solid` 반투명 — 내 말풍선(.me)·상대 말풍선 모두 자연스러운 색) ④ 답장 본문.
  - 인용 영역은 `<button>` 이라 탭/클릭·Enter·Space 로 기존 `jumpToMessage(r.key, null, '')` 를 실행하고, `pointerdown`·`click` 에서 `stopPropagation()` 해 `bindMsgPopup` 의 1초 길게 누르기 메뉴와 겹치지 않습니다.
  - `bub.innerHTML = decorText(...)` 뒤에 `insertBefore` 로 넣어 본문·첨부·체크박스 렌더 순서를 깨지 않습니다.
- ☑️ **말풍선 안 다수 선택·검수 체크박스**
  - 지원 형태: (a) 메시지의 구조화 배열 `choices` / `checklist` (b) 본문의 체크리스트 표시(`- [ ]`, `[ ]`, `☐` 등) 2개 이상 (c) 선택 문맥(`선택·골라·고르·검수·체크·승인·시안·후보·결정·정해·확인해 주`)이 있는 번호/원문자 목록(`1.`, `①`) 2개 이상.
  - 오탐 방지: 체크리스트 표시도 없고 선택 문맥도 없는 일반 공지·날씨·브리핑 요약 목록에는 상자를 만들지 않습니다. 내 글·시스템 글·잠긴(귀속) 글에도 만들지 않습니다.
  - 항목을 1개 이상 체크하면 버튼이 `선택 완료 전송 · N개` 로 바뀌고, 누르면 `✅ 선택 완료 (N/M)` + 고른 항목 텍스트를 기존 `pushReplyTo`(원글 `replies` 기록) → `postReplyLatest`(대회의실 최신 답장 말풍선·인용 포함) 흐름으로 보냅니다.
  - 중복 방지: 보낸 메시지 키를 `localStorage.po_chk_sent` 에 남겨(최근 300개 유지) 다시 그려도 체크박스가 잠기고 버튼이 `전송 완료` 로 바뀝니다.
  - 체크박스 상자는 `pointerdown`/`click` 에서 전파를 막아 말풍선 길게 누르기 메뉴와 겹치지 않고, `input`·`button` 은 `bindMsgPopup` 이 원래 제외합니다.
- 🪶 경량화: CSS는 `.qcard` 7줄을 `.bq`/`.bchk` 로 교체(총 CSS 줄 수 거의 동일), JS는 순수 문자열 파싱 + DOM 생성만 쓰고 라이브러리를 추가하지 않았습니다. 기존 메시지 렌더링·링크 PC/앱 분기·설정 화면·공지 `.apk` 다운로드(`82735b0`)는 건드리지 않았습니다.
- 🏷 버전 표기: `PO_VERSION = '1.19'`, 배지·푸터 `v1.19`, 서비스워커 캐시 `pickle-office-v119`, 안드로이드 `versionCode 18` / `versionName "1.19"`
- 📢 공지사항 v1.19 항목 등록 (RTDB `office/notice/-office-v119` · `office/notices/-office-v119`) · APK: `app/HO그룹_총괄비서실_v1.19.apk`
- 🔑 **서명**: 이번에도 디버그 키스토어로 서명합니다(빌드마다 인증서가 달라짐). 덮어쓰기 설치가 실패하면 기존 앱을 삭제한 뒤 설치해야 합니다. 고정 키 업데이트는 키스토어 secret 연결이 먼저 필요합니다.

## v1.18 변경 (2026-12-08)

- ⚙️ **설정 화면 신설** (지시: ai_room `-P8JPViYceWkfIGNzvwM` · 「바로 진행」)
  - 하단 탭·회의실 상단 탭의 `🔔 알람 ON/OFF` 버튼을 없애고 **⚙️ 설정** 화면으로 옮겼습니다. 알람 상태 저장(`localStorage.po_alarm_on`)·알림 권한 요청·소리/진동 로직(`toggleAlarm`)은 그대로 재사용합니다.
  - 설정 항목은 스크립트의 `PO_SETTINGS` 배열에 `{id, ic, label, desc, ownerOnly?, render}` 를 넣고 빼면 화면·탭에 그대로 반영됩니다(추후 메뉴 추가·삭제용).
  - 설정 탭은 참여자(손님)도 쓸 수 있게 `PUBLIC_TABS`에 넣었습니다 — 알람 ON/OFF는 전원이 쓰는 기능이라서입니다.
- 🌐 **링크 클릭 시 연결할 브라우저 선택**
  - **안드로이드 앱(WebView)**: `PackageManager.queryIntentActivities(ACTION_VIEW, https, BROWSABLE)` 로 설치된 브라우저 목록을 만들어(`Android 11+` 패키지 가시성은 매니페스트 `<queries>` 선언, 권한 추가 없음) `@JavascriptInterface` 로 `getLinkBrowsers()`·`getLinkBrowser()`·`setLinkBrowser(pkg)` 를 노출합니다. 고른 패키지는 `SharedPreferences(po_link/link_browser_pkg)` 에 저장하고, 이후 모든 외부 `http(s)` 링크를 그 패키지 Intent로 엽니다. 미설치·열기 실패 시 시스템 기본 브라우저로 폴백합니다.
  - 웹 JS는 `poOpenLink` 에서 `AndroidBridge.openExternalLink(url)` 을 **먼저** 시도하고, 없거나 실패하면 기존 새 탭 열기를 씁니다.
  - WebView의 `window.open` 은 `setSupportMultipleWindows(false)`(기본값)라 새 창 요청이 만들어지지 않고 `null`을 돌려주며, 그래서 v1.17의 폴백(임시 `<a target=_blank>` 클릭 → `shouldOverrideUrlLoading`)이 그대로 동작해 고른 브라우저로 열립니다. `onCreateWindow`를 켜는 방식은 WebView 안의 Google 로그인 팝업(`signInWithPopup`)까지 가로채 로그인이 깨질 수 있어 쓰지 않았습니다.
  - **웹/PC**: 다른 브라우저 앱을 지정할 수 없으므로 설정 화면에 「웹·PC에서는 브라우저 보안상 현재 쓰는 브라우저의 새 탭으로 열립니다」 안내를 표시하고 기존 새 탭 동작을 유지합니다.
- 🔒 보안: `http(s)` 외 스킴(`javascript:`·`file:`·`intent:`·`data:`·`blob:` 등)은 안드로이드에서도 열지 않고, 웹의 `a.lnk` 클릭 차단(`^https?:\/\/`)도 그대로입니다. v1.16 드래그 선택·복사, v1.17 링크 드래그 방지와 충돌 없게 유지했습니다.
- 🏷 버전 표기: `PO_VERSION = '1.18'`, 배지·푸터 `v1.18`, 서비스워커 캐시 `pickle-office-v118`, 안드로이드 `versionCode 17` / `versionName "1.18"`
- 📥 **공지사항 APK 내려받기 수정** (지시: ai_room `-P8JTq9DamYlCHVDsCtr` · `-P8JTuvvaPAyA6_68ePX` 「공지사항에서 길게 누르거나 짧게 눌러도 파일을 받을 수 없음 · 링크를 눌러도 다운불가」)
  - 원인: 앱 WebView 에 `DownloadListener` 가 없고 `sh53707950.github.io` 가 내부 호스트로 처리돼, 공지의 `<a href="app/…apk" download>` 클릭이 웹뷰 안에서 아무 일도 하지 않았습니다.
  - 웹(`index.html`): 공지 파일 버튼의 `.apk` 클릭을 가로채 `fetch` → `FileReader` → `AndroidBridge.saveBase64File(name, 'application/vnd.android.package-archive', dataUrl)` 로 기기 `Downloads` 에 바로 저장합니다(진행·완료 토스터). 브리지가 없으면(웹·PC) 기존 `<a download>` 그대로, `saveBase64File` 이 없는 구앱은 `openExternalLink`, 실패 시 선택한 브라우저로 폴백합니다. **기존 v1.15 앱도 새로고침만으로 적용**됩니다.
  - 앱(`MainActivity.java`): `setDownloadListener` 추가 — `http(s)` 다운로드는 `DownloadManager`(공용 Downloads, 중복 파일명은 시스템이 번호 부여)로, 그 밖의 스킴은 외부 앱으로 넘깁니다. `isInternalHost` 는 경로가 `.apk` 로 끝나면 `false` 를 돌려 브라우저가 받게 합니다.
- 📢 공지사항 v1.18 항목 등록 (RTDB `office/notice/-office-v118` · `office/notices/-office-v118`) · APK: `app/HO그룹_총괄비서실_v1.18.apk` (29,368 bytes, SHA-256 `dca1a91c…`)
- 🔑 **서명**: 디버그 키스토어로 서명했습니다(cert SHA-256 `d861a91f…`). v1.15 APK의 인증서(`4acd0946…`)와 달라 **덮어쓰기 설치가 되지 않습니다 — 기존 앱 삭제 후 설치**해야 합니다(v1.12~v1.15도 빌드마다 디버그 키가 달라 같은 방식이었습니다). 고정 키로 덮어쓰기 업데이트를 하려면 키스토어 secret 연결이 먼저 필요합니다.

## v1.17 변경 (2026-12-08)

- 🔗 **채팅 링크 클릭 → PC 기본 브라우저 새 탭** (지시: ai_room 「PC용 총괄비서실 채팅방의 url을 클릭시 PC의 기본브라우저로 연결」·「지금 수정해줘요」)
  - 문서 단위 클릭 위임(`a.lnk`)에서 `^https?:\/\/` 만 통과시키고 `ev.preventDefault()` 후 `window.open(href,'_blank')` 로 새 탭을 엽니다. `javascript:`·`file:`·`intent:` 등 다른 스킴은 열지 않고 안내 토스트만 띄웁니다.
  - `window.open` 기능 문자열에 `noopener`를 넣으면 반환값이 `null`이라 팝업 차단과 구분할 수 없습니다. 그래서 새 창을 연 뒤 `w.opener = null`로 끊고, 실제로 막혔을 때만 임시 `<a target="_blank" rel="noopener noreferrer">` 클릭으로 대체합니다(중복 열림 없음).
  - `Ctrl`/`Cmd`/`Shift`/`Alt`·가운데 클릭은 가로채지 않고 브라우저 기본 동작(새 탭·새 창·새 탭으로 저장)에 맡깁니다.
  - 드래그로 글자를 고른 상태(`window.getSelection()`이 비어 있지 않음)에서는 링크를 열지 않아 v1.16 드래그 선택·복사와 충돌하지 않습니다.
  - 터치 기기의 1초 길게 누르기 메뉴(`bindMsgPopup`)는 `A` 태그를 건너뛰므로 그대로 유지됩니다.
- 🖱 **링크 드래그 방지**: `.bubble a.lnk, .mreply a.lnk`에 `-webkit-user-drag:none; cursor:pointer` — 마우스를 누른 채 1~2px 움직여도 링크 고스트 드래그가 시작되지 않아 클릭이 취소되지 않습니다.
- 🏷 버전 표기: `PO_VERSION = '1.17'`, 배지·푸터 `v1.17`, 서비스워커 캐시 `pickle-office-v117`
- 공지사항·브리핑은 이번 건에서 건드리지 않았습니다(RTDB `office/notice` 변경 없음). 안드로이드 앱은 이 페이지를 불러오므로 APK 재빌드 없음

## v1.16 변경 (2026-12-06)

- 🖱️ **메시지 글자 마우스 드래그 선택·복사** (지시 `-P88997Z4brJbSUhhH_Z` · `-P889e0CQZHoveUv8cwB`)
  - 말풍선(`.bubble`)은 그대로 `user-select:none`이고, `@media (hover:hover) and (pointer:fine)` 안에서만 `user-select:text`로 풀었습니다. 데스크톱 웹에서 본문을 드래그해 선택하고 `Ctrl+C` 또는 오른쪽 클릭 → 복사로 복사할 수 있습니다.
  - 휴대폰(터치)은 기존 1초 길게 누르기 메뉴와 겹치지 않도록 예전 그대로입니다 — 1초 길게 누르면 나오는 「복사」·「텍스트 선택」을 씁니다.
  - 사진·첨부파일 칸·버튼은 `user-select:none`·`-webkit-user-drag:none`으로 선택 대상에서 제외했습니다(글자를 고를 때 통째로 잡히지 않게). 링크(`a.lnk`)는 `cursor:pointer` 유지.
  - `bindMsgPopup`: 마우스 화면에서는 `contextmenu` 기본 메뉴를 막지 않고, 드래그로 글자를 고르는 중에는 길게 누르기 메뉴를 열지 않습니다(`_PO_FINE_PTR`).
- 📢 **공지 링크**: `url`이 절대 `http(s)` 주소이고 `.apk`가 아니면 내려받기(`download`) 대신 새 창(`target=_blank`)으로 엽니다.
- 📢 공지사항 v1.16 항목 등록 (RTDB `office/notice/-office-v116` · `office/notices/-office-v116`)
- 📦 서비스워커 캐시 `pickle-office-v116`
- 안드로이드 앱은 이 페이지를 불러오므로 APK 재빌드 없음 (versionCode 16 / versionName 1.15 그대로)

## v1.15 변경 (2026-12-06)

- 🗓 **공지사항 등록일시 최신순 정렬 + 제목줄 날짜 노출**
  - 정렬 기준을 버전 숫자(`noticeVerNum`)에서 **등록일시**(`registeredAt` → `ts` → `date`) 내림차순으로 바꿨습니다. 버전 숫자만 보면 앱 공지(`smartt-watch-bridge v1.0.8` = 108)가 웹 `v1.14`(114)보다 아래로 밀리던 문제가 사라집니다.
  - 접힌 제목줄에도 등록 날짜(`YYYY-MM-DD`)를 표시합니다. `date`에 시각이 있으면 날짜만 잘라 씁니다.
- 🔗 **채팅창 링크 바로가기** (`decorText`)
  - 본문·댓글의 `http://`·`https://` 주소를 `<a target="_blank" rel="noopener noreferrer">`로 바꿉니다. `esc()`로 이스케이프한 뒤 http/https만 링크화해 `javascript:` 등 위험 스킴은 링크가 되지 않습니다.
  - URL 뒤에 붙은 마침표·쉼표·괄호·따옴표는 링크에서 떼고, 닫는 괄호는 짝이 맞을 때만 남깁니다.
  - URL은 사설영역 문자(`\uE000~`) 자리표시자로 잠시 빼 두었다가 @멘션·검색 강조를 마친 뒤 링크로 되돌립니다 — URL 속 `@`나 `href` 속성이 깨지지 않습니다.
- 👤 **유저 아이콘 클릭 → 프로필 창**
  - 메시지 아바타·댓글 이름을 누르면 프로필 창(`userProfileModal`)이 열립니다. 본인은 기존 **프로필 수정** 창으로 이어지고, 다른 사람은 이름·지위·구분·상태·방·마스킹 메일을 **보기 전용**으로 보여 줍니다.
- 🔴 **새 글 `N` 아이콘** (시안 `-P7z69Q-ituVFtrdQkNk` · 엣지 합의)
  - `unreadNew(room)` 하나로 판정: 방별 최신 `ts`(본인 글·`sys` 제외, 댓글·대댓글 포함) vs `localStorage.po_lastSeen[room]`.
  - 하단 `💬 회의실` 탭·방 선택 칩에 8.5px 빨간 `N`, 새 글·새 댓글 말풍선에 12px `N`.
  - 최초 접속은 현재 최신 `ts`로 시드(과거 글 N 도배 방지), 방·탭 전환 또는 맨 아래 도달 시 `lastSeen` 갱신. 비대장 계정은 `ai_room` 로드·판정 모두 제외.
- 📢 공지사항 v1.15 항목 · 안드로이드 앱 v1.15 다운로드 버튼 추가
  - 다운로드 주소: https://sh53707950.github.io/pickle-office/app/HO그룹_총괄비서실_v1.15.apk
- 📦 서비스워커 캐시 `pickle-office-v115`
- 안드로이드 앱 versionCode 16 / versionName 1.15

## v1.14 변경 (2026-12-04)

- 🤖 **작업실 신설** — RTDB `office/messages/ai_room` (시안 `-P7yLhuhkmcdzq-ceprS` · 승인 `-P7yQucsJjOfDpir_AE6`)
  - 회의실 위 **방 선택 칩**(`🏛️ 대회의실` · `🤖 작업실`)을 대장님 계정에만 보여 줍니다. 손님 계정에는 칩도, 방 목록도 보이지 않습니다.
  - **서버에서도 막았습니다**: `office/messages`의 최상위 `.read`를 방별(`$room`)로 옮기고, `ai_room`은 대장 이메일(`sh53707950@gmail.com`)·승계 대장만 읽고 쓸 수 있게 했습니다. 쓰기는 비서 셋이 REST(DB secret)로 하므로 규칙과 무관합니다.
  - 중간 조율은 이 방에서, 대회의실에는 최종 결과만 남기는 운영으로 씁니다.
- 💬 **비서 대댓글도 신규 메시지로** (지시 `-P7yK_QRFWdL0i3elnia`)
  - 발신 이중 기록: 댓글·대댓글 저장(`replies`)과 함께 `replyTo`(+`replyKey`)를 담은 최상위 메시지를 항상 함께 올립니다.
  - 수신 보완: 미러가 없는 댓글도 **댓글 ts**로 신규 판정합니다(원글별 댓글 최대 ts 비교). 같은 댓글을 가리키는 미러가 있으면 알림은 한 번만 띄웁니다(±6초·같은 내용 중복 억제).
  - 알림 문구는 `○○님 메시지에 댓글 · 이름` / `○○님 댓글에 답글 · 이름`이고, 누르면 그 방의 원글 위치로 이동합니다.
  - 새 댓글이 붙은 말풍선은 자동 펼침, 다른 방에 있으면 `💬 댓글 N개 · 새 N` 배지가 붙습니다. 안드로이드 위젯 최신글도 댓글·대댓글까지 반영합니다.
  - 알림 tag는 방별(`po-hall` · `po-ai_room`)로 분리했습니다.
- 🔐 **고정 키스토어 서명 준비** — `android/app/build.gradle`이 `PO_KEYSTORE_BASE64`·`PO_KEYSTORE_FILE`·`PO_KEYSTORE_PASSWORD`·`PO_KEY_ALIAS`·`PO_KEY_PASSWORD`를 읽어 release/debug 두 변형을 같은 키로 서명합니다. 키가 없으면 지금처럼 디버그 키로 서명해 빌드는 성공합니다. 배포 APK는 두 변형 모두 `debuggable=false` 유지.
  - ⚠️ GitHub App에 `workflows` 권한이 없어 `.github/workflows/build-apk.yml`은 아직 못 바꿉니다. secrets를 빌드에 넘기는 워크플로는 `ci/build-apk.workflow.yml`에 그대로 준비해 두었습니다(대장님 웹 편집 또는 `@simsangho2` 연결 후 붙여넣기).
- 📢 공지사항 v1.14 항목 · 안드로이드 앱 v1.14 다운로드 버튼 추가
  - 다운로드 주소: https://sh53707950.github.io/pickle-office/app/HO그룹_총괄비서실_v1.14.apk
- 📦 서비스워커 캐시 `pickle-office-v114`
- 안드로이드 앱 versionCode 15 / versionName 1.14

## v1.13 변경 (2026-12-04)

- 🔄 웹 화면 방향(회전) 설정 신설 — 👑 프로필 → 「화면 방향」(기기 설정 따름 · 세로 고정 · 가로 고정)
- 📢 공지 5개 노출 + 「더보기 / 접기」
- 안드로이드 앱 versionCode 14 / versionName 1.13 · 서비스워커 캐시 `pickle-office-v113`

## v1.12 변경 (2026-12-04)

- 🔄 **웹에서 기기 회전을 꺼도 화면이 돌던 오류 수정** (지시 `-P7w0hEaGa6Yo1Vagd0L`)
  - 원인: `manifest.json`의 `"orientation": "any"` — 홈 화면에 설치한 PWA(standalone)는 이 값이 있으면 기기 자동 회전 잠금을 무시하고 화면을 돌렸습니다. **키 자체를 삭제**해 기기 회전 설정을 그대로 따르게 했습니다.
  - 웹 코드에는 `screen.orientation.lock()`·강제 회전 코드가 없고, 안드로이드 앱도 `screenOrientation="user"`(기기 설정 존중)라 앱 쪽 수정은 필요 없었습니다.
  - 서비스워커 캐시 이름을 `pickle-office-v112`로 올려, 홈 화면 앱에 남아 있던 옛 manifest가 갱신되게 했습니다.
- 🌙 **기기 시스템 테마(라이트/다크) 대응** (지시 `-P7w0sIazPph3Yud4Auz`)
  - `color-scheme: light dark`, `meta[name="theme-color"]` 2개(라이트/다크 미디어), `@media (prefers-color-scheme: dark)` 다크 팔레트 추가
  - 하드코딩 색 300여 곳을 CSS 변수 토큰(`--s-` 배경 · `--t-` 글자 · `--l-` 선)으로 바꾸고, **라이트 값은 기존 색 그대로** 두어 기존 화면 색감은 바뀌지 않습니다.
  - 실행 중 기기 테마가 바뀌면 `matchMedia('(prefers-color-scheme: dark)')` 변경 이벤트로 상태바 색·`theme-color`를 즉시 갱신합니다.
  - 안드로이드: `PoTheme`(values/values-night) + `windowBackground`·상태바 색, `onConfigurationChanged`에서 WebView 바탕색·상태바 재적용, WebView 자동 다크 변환(`setAlgorithmicDarkeningAllowed(false)`) 차단
- 🔒 **배포 APK 보안** — `debug`·`release` 두 빌드 모두 `debuggable false`(디버거 미부착). 서명 키가 있는 환경에서 `assembleRelease`를 돌리면 그 키로 서명된 APK가 나옵니다.
- 📢 공지사항에 v1.12 항목·안드로이드 앱 v1.12 다운로드 버튼 추가
  - 다운로드 주소: https://sh53707950.github.io/pickle-office/app/HO그룹_총괄비서실_v1.12.apk
- 📦 서비스워커 캐시 `pickle-office-v112`
- 안드로이드 앱 versionCode 13 / versionName 1.12

## v1.11 변경 (2026-12-03)

- 👥 **참여인원·AI비서 자동 추가** — 참여인원 목록은 RTDB `office/assistants` 실시간 구독으로만 그린다(하드코딩 없음).
  - 입장 승인 시 `office/assistants/<uid>` 자동 생성(기존 동작 유지)
  - 승인된 이메일로 새 기기에서 들어와 uid가 바뀐 경우에도 `ensureSelfAssistant()`가 자기 기록을 자동 생성 (이름·지위는 대장님이 정한 값)
- 💬 **답할 비서 선택 자동 구성** — 하드코딩 `MENTION_TARGETS`(오르비아·이루비아·오르비아룸) 삭제, `renderSenders()`가 참여인원 전부(AI비서·사람)를 order 순으로 그린다. 새 인원·새 AI비서가 추가되면 ＋ 시트에 바로 나타나고, 삭제되면 선택이 `@all`로 돌아간다.
- 🏷 **멘션·답장 대상 인식 동적화** — `detectMentionTarget()`이 참여인원 이름을 긴 이름 우선으로 매칭(이름에 공백이 있어도 `@김 실장`처럼 인식). 메시지의 `→ 답장 대상` 표시도 `toLabel()`로 해석해 내 이름이면 `(나에게)`를 붙인다.
- 🧩 **메시지 표시 보완** — 발신 정보(sid/이름)가 비어 있는 메시지는 `astBySid()`/`astByName()`으로 참여인원 기록에서 이름·이모지·지위·색을 채워 표시.
- 🤖 참여인원 카드에 `🤖 AI비서` / `👤 참여자` 구분 표시 추가.
- 🔒 보안: 승인 절차·RTDB 규칙(`office/assistants`는 로그인 멤버 쓰기, 대장 관리) 그대로, 새 권한 없음.
- 📢 공지사항에 v1.11 항목·안드로이드 앱 v1.11 다운로드 버튼 추가 (기본은 접힘)
  - 다운로드 주소: https://sh53707950.github.io/pickle-office/app/HO그룹_총괄비서실_v1.11.apk
- 📦 서비스워커 캐시 `pickle-office-v111` · `.apk`·`app/` 경로는 캐시 우회 유지
- 안드로이드 앱 versionCode 12 / versionName 1.11

## v1.10 변경 (2026-12-03)

- 💬 **답할 비서 선택에 「오르비아룸」(@오르비아룸) 추가** — 회의실 입력줄 ＋ 시트의 선택지에 `@all`·`@오르비아`·`@이루비아`와 같은 방식으로 추가. 보내면 `@오르비아룸 ` 멘션이 붙고, 메시지의 답장 대상(→ 표시)도 오르비아룸으로 잡힙니다. (지시 `-P7u2Ov2LMuQo4vrAuMO`)
- 🧪 **승인된 참여인원도 오피스맵 체험단 진행내역 공개** — `office/trials` 실시간 구독을 대장 전용에서 로그인 참여인원 전체로 옮겨, 오피스맵 `🧪 체험단 진행내역` 요약 바와 `🧪 체험단` 목록이 참여인원 화면에도 채워집니다. 추가·수정·삭제·완료 30일 자동 정리는 계속 대장 전용. (지시 `-P7u2d2WVGoyWcZJ6x1y`)
- 📢 공지사항에 v1.10 항목·안드로이드 앱 v1.10 다운로드 버튼 추가 (기본은 접힘)
  - 다운로드 주소: https://sh53707950.github.io/pickle-office/app/HO그룹_총괄비서실_v1.10.apk
- 📦 서비스워커 캐시 `pickle-office-v110` · `.apk`·`app/` 경로는 캐시 우회 유지
- 안드로이드 앱 versionCode 11 / versionName 1.10

## v1.9 변경 (2026-12-03)

- 🏢 이름 변경 — 「합동비서실」 → **HO그룹 총괄비서실** (웹 타이틀·헤더·푸터·공지·PWA manifest·안드로이드 앱 이름·알림 문구)
- 🔐 **입장 승인·로그인 전 공지사항 전용 화면** — 미로그인·미승인 접속자에게는 공지사항과 입장 승인·로그인 안내문(로그인/입장 요청 버튼)만 보이고, 오피스맵·회의실·체험단·참여인원·메모는 숨김
- 📢 **공지사항 리스트(아코디언)** — 화면에 들어오면 **모두 접힌 상태**로 보이고, 제목을 클릭(터치)하면 상세 내용이 펼쳐지고 다시 누르면 접힘. 로그인 후 오피스맵 상단 `📢 공지사항`에서도 같은 목록
  - 최신 공지에 **안드로이드 앱 v1.9 다운로드 버튼** 포함 — 로그인 없이 바로 내려받기 (`download="HO그룹_총괄비서실_v1.9.apk"`)
  - 다운로드 주소: https://sh53707950.github.io/pickle-office/app/HO그룹_총괄비서실_v1.9.apk
  - 기본값(`PO_NOTICES`)으로 로그인 전에도 즉시 표시되고, Firebase RTDB `office/notice` 값이 읽히면 그 공지를 목록 맨 위에 반영
- 📦 서비스워커 캐시 `pickle-office-v19` · `.apk`·`app/` 경로는 캐시 우회 유지
- 🧹 오피스맵 최상단 칩(「🟢 1개 방 가동」·「👥 참여인원」) 삭제 — 대회의실 지시 `-P7twOP6G5L8nCW2sh_k`
- 안드로이드 앱 versionCode 10 / versionName 1.9

## v1.8 변경 (2026-12-03)

- 📢 오피스맵 상단에 **공지사항 카드** 추가 — 최신 안드로이드 앱(`v1.8`) 안내와 **다운로드 버튼**
  - 대장·승인 참여자·게스트 모두 별도 로그인 없이 바로 내려받기 (`download="심상호_합동비서실_v1.8.apk"`)
  - 다운로드 주소: https://sh53707950.github.io/pickle-office/app/심상호_합동비서실_v1.8.apk
  - Firebase RTDB `office/notice` 값이 있으면 버전·제목·변경 요약·다운로드 주소를 실시간으로 반영하고, 값이 없거나 불러오기 전에는 기본값(`v1.8`)으로 바로 표시
- 📦 서비스워커: `.apk` 파일과 `app/` 경로는 캐시를 거치지 않고 항상 최신 파일을 받도록 처리 (구버전 APK 방지)
- 🧹 오피스맵·체험단·참여인원 화면 상단의 안내 카드를 정리 (관리 화면을 바로 보이게)
- 안드로이드 앱 versionCode 9 / versionName 1.8 · 서비스워커 캐시 `pickle-office-v18`

## v1.7 변경 (2026-12-03)

- 🖐️ 화면을 좌·우로 스와이프하면 탭이 이동 (오피스맵·회의실·체험단·참여인원·메모 순서, 권한에 따라 보이는 탭만 순환)
  - 입력창·글자 선택·가로 스크롤 영역·열린 창(모달·시트·사진 보기) 위에서는 동작하지 않음
- 📱 안드로이드: 화면 방향을 `user`로 변경 — 기기의 자동 회전이 켜져 있을 때만 화면이 돌아감 (v1.6의 `fullSensor` 강제 회전 해제). 회전 시 WebView 상태(로그인·스크롤·입력 중인 글)는 그대로 유지
- 🧹 입력창 위 줄바꿈·전송 안내 문구(`Enter 전송 · Alt+Enter 줄바꿈`) 삭제 및 관련 CSS 정리
- 안드로이드 앱 versionCode 8 / versionName 1.7 · 서비스워커 캐시 `pickle-office-v17`

## v1.6 변경 (2026-12-03)

- 🧪 체험단 메뉴·오피스맵 체험단 요약 바를 모든 참여인원이 볼 수 있게 공개 (추가·수정·삭제·완료 30일 자동 정리는 대장 전용 유지)
- 📱 웹·앱 가로/세로 회전 지원 — 화면 방향 고정 해제, 회전해도 WebView 상태(로그인·스크롤·입력) 유지
- 안드로이드 앱 versionCode 7 / versionName 1.6

👉 https://sh53707950.github.io/pickle-office/
