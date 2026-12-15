#!/usr/bin/env bash
# #SCAN_TOOL_SELF — 점검 도구 자신(자기 패턴 정의는 검사에서 제외)
# 사용: bash scripts/scan-release.sh <디렉터리|파일...> [옵션]
exec python3 "$(cd "$(dirname "$0")" && pwd)/security_check.py" --mode release "$@"
