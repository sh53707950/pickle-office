# 고정 키스토어 서명 연결 안내 (v1.14)

`android/app/build.gradle`은 아래 이름의 **환경변수**를 읽어 release·debug 두 변형을 같은 키로 서명합니다.
값이 없으면 지금처럼 디버그 키로 서명해 빌드는 그대로 성공합니다(서명은 매번 달라져 덮어쓰기 업데이트는 안 됨).

| 이름 | 설명 |
|---|---|
| `PO_KEYSTORE_BASE64` | 키스토어 파일의 base64 문자열 (권장) |
| `PO_KEYSTORE_FILE` | 키스토어 파일 경로 (로컬 빌드용) |
| `PO_KEYSTORE_PASSWORD` | 키스토어 암호 |
| `PO_KEY_ALIAS` | 키 별칭 |
| `PO_KEY_PASSWORD` | 키 암호 (없으면 키스토어 암호와 같다고 봄) |
| `PO_KEYSTORE_TYPE` | 키스토어 형식 (기본 `PKCS12`) |

## 남은 일 — 워크플로에 secrets 넘기기

GitHub App 연결에는 `workflows` 권한이 없어 `.github/workflows/build-apk.yml`을 이 저장소에서 바꿀 수 없습니다
(`refusing to allow a GitHub App to create or update workflow ... without workflows permission`).

1. GitHub → 이 저장소 → **Settings → Secrets and variables → Actions** 에 위 5개 secret 등록
   (키스토어 파일은 아래로 base64 문자열을 만들어 `PO_KEYSTORE_BASE64`에 붙여넣기)
   ```sh
   base64 -w 0 release.keystore   # macOS: base64 -i release.keystore | tr -d '\n'
   ```
2. **Settings → Actions → General → Workflow permissions** 에서 워크플로 수정이 가능한 계정으로
   `.github/workflows/build-apk.yml`을 `ci/build-apk.workflow.yml` 내용으로 바꿔 커밋
3. 다음 빌드부터 서명이 고정되어, 앱을 지우지 않고 새 APK를 덮어쓰기 설치할 수 있습니다.
   빌드 로그에 `PO signing: 고정 키스토어 서명 사용 (alias=...)`가 찍히면 적용된 것입니다.

> 키스토어 파일과 암호는 이 저장소(공개)에 올리지 않습니다.
