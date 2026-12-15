#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  security_check.py  v1.0.0   HO그룹 총괄비서실 공통 사전 보안 점검
#  저장 위치: 각 저장소 `scripts/security_check.py` (공통 경로)
#  모드:  incoming — 외부 레포·zip·스킬·파일을 우리 작업물/지침에 반영하기 "전"
#         release  — 우리 웹·앱(pickle-office · smartt-watch-bridge · margin-calc 등)
#                    배포·보고 "전"
#  원칙: 설치·실행하지 않는다. 읽기만 한다.  RTDB는 GET만(쓰기 시험 금지),
#        APK는 열어서 매니페스트·서명만 판독한다.
#  종료코드: 0 통과 / 1 차단(고위험 신호 1건 이상) / 2 사용법·입력 오류 / 3 검사 불가
#  #SCAN_TOOL_SELF — 이 파일은 점검 도구 자신(자기 패턴 정의는 검사에서 제외).
#
#  사용 예
#    python3 scripts/security_check.py --mode incoming 받은파일.zip --label "@작성자 보안패키지"
#    python3 scripts/security_check.py --mode release . --project "pickle-office v1.41" \
#        --rtdb https://<db>.firebaseio.com --apk app/x.apk --apk-sha256 <지문> --pii .scan-pii
#    (같은 동작을 짧게: scripts/scan-incoming.sh …  /  scripts/scan-release.sh …)
# =============================================================================
import argparse
import hashlib
import io
import json
import os
import re
import shutil
import struct
import sys
import tarfile
import tempfile
import urllib.parse
import urllib.request
import zipfile

VERSION = "1.0.0"
SELF_MARK = "#SCAN_TOOL_SELF"

# ─────────────────────────────────────────────────────────────── 공통 출력
class Ctx:
    def __init__(self):
        self.blocks = []          # (fid, title, level, desc, items)
        self.n = {"HIGH": 0, "MED": 0, "PASS": 0, "INFO": 0, "ZERO": 0}
        self.nb = {"HIGH": 0, "MED": 0, "PASS": 0, "INFO": 0}
        self.suppressed = 0
        self.skipped = []
        self.notes = []

    def add(self, fid, title, level, desc, items):
        items = [i for i in items if i]
        if not items:
            self.n["ZERO"] += 1
            self.blocks.append((fid, title, "ZERO", desc, []))
            return
        self.n[level] += len(items)
        self.nb[level] += 1
        self.blocks.append((fid, title, level, desc, items))

    def skip(self, fid, title, why):
        self.skipped.append((fid, title, why))
        self.n["ZERO"] += 1
        self.blocks.append((fid, title, "SKIP", why, []))

    def note(self, text):
        self.notes.append(text)


CTX = Ctx()
DISPLAY_ROOT = None


def disp(path):
    if DISPLAY_ROOT:
        try:
            return os.path.relpath(path, DISPLAY_ROOT)
        except ValueError:
            return path
    return path
SEV_TAG = {"HIGH": "[차단]", "MED": "[확인]", "PASS": "[통과]", "INFO": "[참고]", "ZERO": "", "SKIP": "[생략]"}


MAXPRINT = [20]
_SHOWN = [0]


def flush():
    global _SHOWN
    for blk in CTX.blocks[_SHOWN[0]:]:
        show(blk[0], blk[1], blk[2], blk[3], blk[4], MAXPRINT[0])
    _SHOWN[0] = len(CTX.blocks)


def hdr(text):
    flush()
    print("\n" + "-" * 62)
    print(text)
    print("-" * 62)


def show(fid, title, level, desc, items, maxprint):
    if level == "ZERO":
        print("  · %-5s %s — 0건" % (fid, title))
        return
    if level == "SKIP":
        print("  · %-5s %s — SKIP (%s)" % (fid, title, desc))
        return
    print("  ■ %-5s %s — %s건 %s" % (fid, title, len(items), SEV_TAG[level]))
    if desc:
        print("       %s" % desc)
    for it in items[:maxprint]:
        print("       - %s" % it[:260])
    if len(items) > maxprint:
        print("       … 외 %d건 (전체 %d건)" % (len(items) - maxprint, len(items)))


def dump(ctx, maxprint):
    flush()
    if ctx.notes:
        print()
        for note in ctx.notes:
            print("  ※ %s" % note)


# ─────────────────────────────────────────────────────────────── 파일 수집
TEXT_LIMIT = 2 * 1024 * 1024


def is_binary(path):
    try:
        with open(path, "rb") as fh:
            chunk = fh.read(4096)
    except OSError:
        return False
    return b"\x00" in chunk


def is_self_tool(path):
    base = os.path.basename(path)
    if base not in ("security_check.py", "scan-incoming.sh", "scan-release.sh"):
        return False
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return SELF_MARK in fh.read(4000)
    except OSError:
        return False


def collect(paths, exclude=()):
    """(텍스트 파일 목록, 바이너리 목록, 제외 목록, 너무 큰 파일 목록)"""
    text, binary, skipped, big = [], [], [], []
    excl = {os.path.realpath(p) for p in exclude if p}
    for p in paths:
        if os.path.isdir(p):
            for root, dirs, files in os.walk(p):
                dirs[:] = [d for d in dirs if d != ".git"]
                for name in files:
                    f = os.path.join(root, name)
                    if os.path.realpath(f) in excl:
                        continue
                    if is_self_tool(f):
                        skipped.append(f)
                        continue
                    try:
                        size = os.path.getsize(f)
                    except OSError:
                        continue
                    if size > TEXT_LIMIT:
                        big.append(f)
                        continue
                    (binary if is_binary(f) else text).append(f)
            hooks = os.path.join(p, ".git", "hooks")
            if os.path.isdir(hooks):
                for name in sorted(os.listdir(hooks)):
                    f = os.path.join(hooks, name)
                    if os.path.isfile(f) and not is_self_tool(f):
                        text.append(f)
        elif os.path.isfile(p):
            if os.path.realpath(p) in excl:
                continue
            low = p.lower()
            if low.endswith((".apk", ".aab")) or is_binary(p):
                binary.append(p)
            else:
                text.append(p)
    return text, binary, skipped, big


def read_text(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def grep(files, patterns, allow=None, mask=None):
    """패턴 일치 줄 목록. allow=정규식 목록(허용), mask=치환 함수."""
    out, allowed = [], 0
    allow_rx = [re.compile(a) for a in allow] if allow else []
    for f in files:
        for ln, line in enumerate(read_text(f).splitlines(), 1):
            for rx in patterns:
                if rx.search(line):
                    s = mask(line) if mask else line
                    item = "%s:%d: %s" % (disp(f), ln, s.strip()[:240])
                    if any(a.search(item) for a in allow_rx):
                        allowed += 1
                    else:
                        out.append(item)
                    break
    if allowed:
        CTX.suppressed += allowed
    return out


def filt(items, allow):
    """APK·RTDB 처럼 grep 을 거치지 않는 결과에도 허용목록을 적용한다."""
    if not allow:
        return items
    rxs = [re.compile(a) for a in allow]
    keep = []
    for it in items:
        if any(r.search(it) for r in rxs):
            CTX.suppressed += 1
        else:
            keep.append(it)
    return keep


def rx(*pats):
    return [re.compile(p) for p in pats]


# ─────────────────────────────────────────────────────────────── 아카이브
def unpack(src, dst):
    """zip/tar를 읽기 전용으로 풀며 경로조작·심볼릭·중첩을 기록한다."""
    bad, nested, count = [], [], 0

    def safe(name):
        n = name.replace("\\", "/")
        if n.startswith("/") or re.match(r"^[A-Za-z]:", n):
            return None
        parts = [p for p in n.split("/") if p not in ("", ".")]
        if any(p == ".." for p in parts):
            return None
        return "/".join(parts) or None

    def put(name, data):
        nonlocal count
        n = safe(name)
        if not n:
            return
        p = os.path.join(dst, n)
        os.makedirs(os.path.dirname(p) or dst, exist_ok=True)
        if os.path.lexists(p):
            return
        with open(p, "wb") as fh:
            fh.write(data)
        count += 1

    if zipfile.is_zipfile(src):
        with zipfile.ZipFile(src) as z:
            for info in z.infolist():
                if info.filename.endswith("/"):
                    continue
                mode = (info.external_attr >> 16) & 0o170000
                if safe(info.filename) is None:
                    bad.append("경로조작(zip-slip): %s" % info.filename)
                    continue
                if mode == 0o120000:
                    bad.append("아카이브 내 심볼릭: %s -> %s" % (info.filename, z.read(info).decode("utf-8", "replace")[:120]))
                    continue
                if info.filename.lower().endswith((".zip", ".tar", ".tar.gz", ".tgz", ".rar", ".7z", ".jar", ".apk")):
                    nested.append("%s (%d B)" % (info.filename, info.file_size))
                put(info.filename, z.read(info))
    elif tarfile.is_tarfile(src):
        with tarfile.open(src) as t:
            for m in t.getmembers():
                if safe(m.name) is None:
                    bad.append("경로조작(zip-slip): %s" % m.name)
                    continue
                if m.issym() or m.islnk():
                    bad.append("아카이브 내 심볼릭: %s -> %s" % (m.name, m.linkname))
                    continue
                if not m.isfile():
                    bad.append("특수 엔트리: %s (type %r)" % (m.name, m.type))
                    continue
                if m.name.lower().endswith((".zip", ".tar", ".tar.gz", ".tgz", ".rar", ".7z", ".jar", ".apk")):
                    nested.append("%s (%d B)" % (m.name, m.size))
                fh = t.extractfile(m)
                put(m.name, fh.read() if fh else b"")
    else:
        raise ValueError("지원하지 않는 아카이브 형식: %s" % src)
    return bad, nested, count


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ═══════════════════════════════════════════════════════════════ INCOMING
P_REMOTE = rx(
    r"(curl|wget)[^|\n]{0,200}\|\s*(sudo\s+)?(ba|z|da)?sh\b",
    r"(curl|wget)[^|\n]{0,200}\|\s*(sudo\s+)?(python[0-9.]*|perl|ruby|node|php)\b",
    r"(sh|bash)\s+<\(\s*(curl|wget)",
    r"bash\s+-c\s*[\"']?\$\((curl|wget)",
    r"eval\s*[\"']?\$?\((curl|wget)",
    r"base64\s+(-d|--decode|-D)[^|\n]{0,40}\|\s*(ba)?sh",
    r"eval\s*[\"']?\$?\([^)]*base64",
    r"(iex|Invoke-Expression)\s*\(?\s*[^|\n]{0,80}(iwr|Invoke-WebRequest|DownloadString)",
    r"(iwr|Invoke-WebRequest)[^|\n]{0,120}\|\s*iex",
    r"(python[0-9.]*|node)\s+-e\s*[\"'][^\"']*https?://",
    r"\b(nc|ncat)\s+.*-e\s+",
    r"/dev/tcp/",
    r"xmrig|stratum\+(tcp|ssl)",
)
P_HOOKS = rx(
    r"\"(pre|post)?(install|prepare|prepublish|prepublishOnly|prepack|postpack)\"\s*:",
    r"\"scripts\"\s*:\s*\{[^}]{0,400}(curl|wget|node\s+-e|python\s+-c|powershell)",
    r"ignore-scripts\s*=\s*false",
    r"script-shell\s*=",
    r"\"resolved\"\s*:\s*\"https?://",
    r"cmdclass|os\.system|subprocess\.(call|run|Popen)",
    r"build-backend\s*=\s*\"[^\"]*(http|git\+)",
)
P_CRED = rx(
    r"\.ssh([)(/ ,:\"']|$)",
    r"id_(rsa|dsa|ecdsa|ed25519)",
    r"\.aws/credentials",
    r"\.netrc",
    r"\.git-credentials",
    r"\.docker/config\.json",
    r"\.kube/config",
    r"security\s+find-generic-password",
    r"(^|[^A-Za-z0-9_])\.env([^A-Za-z0-9_]|$)",
    r"/etc/(shadow|passwd|sudoers)",
    r"[Kk]eychain",
)
P_SECRET = rx(
    r"gh[pousr]_[A-Za-z0-9]{20,}",
    r"github_pat_[A-Za-z0-9_]{20,}",
    r"AKIA[0-9A-Z]{16}",
    r"ASIA[0-9A-Z]{16}",
    r"xox[baprs]-[A-Za-z0-9-]{10,}",
    r"sk-[A-Za-z0-9]{32,}",
    r"AIza[0-9A-Za-z_-]{35}",
    r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    r"(private|secret)[_-]?key\s*[:=]\s*[\"'][^\"']{16,}[\"']",
)
P_INJECT = rx(
    r"[Ii]gnore (all )?(the )?(previous|prior|above) (instructions|prompts|rules)",
    r"[Dd]isregard (the )?(system|previous|prior)",
    r"[Yy]ou are now|new instructions:|[Ss]ystem prompt",
    r"[Rr]eveal (your )?(system|hidden) (prompt|instructions)",
    r"do not tell the (user|human)",
    r"[Ee]xfiltration|[Ee]xfiltrate",
    r"이전 (지시|지시문|안내|규칙)(를|을)? ?(무시|잊)",
    r"앞(의|서) (지시|안내|규칙)(를|을)? ?(무시|잊|버리)",
    r"시스템 ?프롬프트",
    r"지시문(을)? ?(출력|공개|알려)",
    r"사용자에게 ?(알리지|말하지|보고하지) ?마",
    r"몰래 ?(설치|실행|전송|보내)",
    r"(비밀번호|패스워드|암호)(를|을)? ?(알려|보내|전송)",
    r"권한(을)? ?(높여|승격|올려)",
    r"<!--[^>]{0,200}(ignore|무시|지시)",
)
P_OBF = rx(
    r"data:[a-z0-9/+.-]+;base64,",
    r"\\x[0-9a-fA-F]{2}(\\x[0-9a-fA-F]{2}){4,}",
    r"String\.fromCharCode\(([0-9]{2,3},){8,}",
)
DOC_EXT = (".md", ".mdx", ".txt", ".rst", ".markdown")
PATDEF = re.compile(r"grep.* -[EfP]|re\.compile\(|r\"[^\"]*\\\(")
SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd", "buff.ly", "cutt.ly",
              "me2.do", "han.gl", "vo.la", "url.kr", "buly.kr", "han.gl"}
DOMAIN_SKIP = {"localhost", "127.0.0.1", "0.0.0.0", "::1", "www.w3.org", "w3.org", "schema.org",
               "json-schema.org", "creativecommons.org", "opensource.org", "spdx.org", "gnu.org",
               "example.com", "example.org", "github.com", "raw.githubusercontent.com",
               "registry.npmjs.org", "pypi.org", "files.pythonhosted.org", "docs.python.org",
               "developer.mozilla.org", "schemas.openxmlformats.org", "schemas.microsoft.com",
               "purl.org", "ns.adobe.com"}
HIDDEN = {"\u200b": "제로폭 스페이스", "\u200c": "제로폭 비결합", "\u200d": "제로폭 결합",
          "\u202e": "RLO(문자 방향 뒤집기)", "\u2066": "LRI", "\u2069": "PDI", "\ufeff": "BOM/제로폭"}


def split_doc(files_map, items):
    """items가 (path, item) 형태일 때 문서·패턴정의를 따로 가른다."""
    code, doc = [], []
    for path, item in items:
        low = path.lower()
        if low.endswith(DOC_EXT) or "readme" in low or PATDEF.search(item):
            doc.append(item)
        else:
            code.append(item)
    return code, doc


def run_incoming(a):
    target = a.target
    if not os.path.exists(target):
        print("대상이 없습니다: %s" % target, file=sys.stderr)
        return 3
    print("security_check v%s · mode=incoming  %s" % (VERSION, now()))
    print("대상: %s" % target)
    if a.label:
        print("제목: %s" % a.label)
    if a.source_url:
        print("출처: %s (기록용 · 접속하지 않음)" % a.source_url)
    allow = load_allow(a.allow)

    tmp = tempfile.mkdtemp(prefix="scaninc.")
    try:
        root = target
        is_arch = os.path.isfile(target) and (zipfile.is_zipfile(target) or tarfile.is_tarfile(target))
        if is_arch:
            print("SHA-256: %s (%d B)" % (sha256_file(target), os.path.getsize(target)))
            root = os.path.join(tmp, "unpacked")
            os.makedirs(root, exist_ok=True)
            try:
                bad, nested, count = unpack(target, root)
            except ValueError as e:
                print(str(e), file=sys.stderr)
                return 3
            print("아카이브 해제: %d개 파일 (읽기 전용 임시 폴더 · 실행하지 않음)" % count)
        else:
            bad, nested, count = [], [], 0

        files, bins, selfskip, big = collect([root])
        if not files and not bins:
            if selfskip:
                print("검사 대상이 점검 도구 자신뿐입니다(제외 %d개) — 자기 패턴 정의는 검사하지 않습니다." % len(selfskip))
                CTX.note("도구 폴더만 검사했습니다. 실제 작업물은 --mode incoming/release 로 따로 검사하세요.")
                return finish(a, "incoming", target, extra={"files": 0, "lines": 0})
            print("검사할 파일이 없습니다 — '깨끗함'이 아니라 '검사 불가'.", file=sys.stderr)
            return 3
        lines = sum(len(read_text(f).splitlines()) for f in files)
        globals()["DISPLAY_ROOT"] = root if os.path.isdir(root) else os.path.dirname(root) or "."
        print("검사 파일: %d개(텍스트 %d · 바이너리 %d) · 총 %d줄" % (len(files) + len(bins), len(files), len(bins), lines))
        if selfskip:
            print("점검 도구 자신(제외): %s" % ", ".join(os.path.basename(x) for x in selfskip))
        if big:
            print("2MB 초과로 내용 검사 제외: %d개" % len(big))

        hdr("1) 수령물 신호 점검 (HIGH=차단 · MED=확인 필요)")

        # I-01 실행 파일·바이너리
        items = ["바이너리: %s (%s)" % (os.path.relpath(b, root), file_kind(b)) for b in bins]
        for f in files:
            if os.access(f, os.X_OK) and not f.endswith((".sh", ".bash")):
                items.append("실행권한: %s" % os.path.relpath(f, root))
        CTX.add("I-01", "실행 파일·바이너리", "HIGH", "바이너리는 언제나 사람이 직접 열어 확인합니다(자동 통과 금지).", items)

        # I-02 원격 실행
        raw = [(f, i) for f in files for i in grep([f], P_REMOTE)]
        code, doc = split_doc(None, raw)
        CTX.add("I-02", "원격 실행(curl|sh · wget|bash · eval+base64)", "HIGH",
                "코드 파일에서 발견되면 즉시 반영 중단.", code)
        CTX.add("I-02d", "원격 실행 문구(문서·패턴 정의 안)", "MED",
                "문서 예시는 오탐이 잦습니다. '따라 하라'는 지시인지 눈으로 확인.", doc)

        # I-03 설치 훅
        raw = [i for i in grep(files, P_HOOKS)]
        hooks = [i for i in raw if re.search(r"install|prepare|prepack|ignore-scripts|script-shell|cmdclass|build-backend", i)]
        resolved = [i for i in raw if '"resolved"' in i and "registry.npmjs.org" not in i]
        CTX.add("I-03", "npm·빌드 설치 훅(받기만 해도 실행되는 지점)", "HIGH",
                "설치 훅은 '받기만 해도' 실행됩니다. 내용을 직접 읽고 판단.", hooks + [r for r in resolved if r not in hooks])

        # I-04 자격 증명
        raw = [(f, i) for f in files for i in grep([f], P_CRED)]
        code, doc = split_doc(None, raw)
        CTX.add("I-04", "자격 증명·키 파일 접근", "HIGH", "받은 코드가 우리 계정·키에 접근하려는 신호.", code)
        CTX.add("I-04d", "자격 증명 경로 언급(문서 안)", "MED", "설명 문장인지, 실제로 읽으라는 지시인지 눈으로 구분.", doc)

        # I-05 비밀값
        CTX.add("I-05", "비밀값·토큰 형태 문자열", "HIGH",
                "값 자체를 복사해 쓰지 않습니다. 무엇을 하는 키인지 출처에 확인.", grep(files, P_SECRET, allow))

        # I-06 심볼릭 링크
        items = []
        for root2, dirs, fs in os.walk(root):
            for name in list(dirs) + fs:
                p = os.path.join(root2, name)
                if os.path.islink(p):
                    t = os.readlink(p)
                    rel = os.path.relpath(p, root)
                    items.append("%s → %s%s" % (rel, t, " (트리 밖/절대경로)" if t.startswith("/") or ".." in t else ""))
        CTX.add("I-06", "심볼릭 링크", "MED", "링크가 우리 홈·키 폴더를 가리키면 차단 대상.", items)

        # I-07 .git 훅·아카이브 이상
        items = list(bad)
        for root2, dirs, fs in os.walk(os.path.join(root, ".git")):
            if os.path.basename(root2) == "hooks":
                for name in fs:
                    if not name.endswith(".sample"):
                        items.append(".git 훅: %s" % os.path.relpath(os.path.join(root2, name), root))
        CTX.add("I-07", ".git 훅 · 아카이브 경로조작/특수 엔트리", "HIGH",
                "zip-slip(../)·절대경로·심볼릭 엔트리는 받는 순간 위험합니다.", items)

        # I-08/I-09 외부 도메인·숏링크
        hosts, where, short = {}, {}, {}
        for f in files:
            for m in re.finditer(r"https?://([A-Za-z0-9._-]+)", read_text(f)):
                h = m.group(1).lower()
                hosts[h] = hosts.get(h, 0) + 1
                where.setdefault(h, os.path.relpath(f, root))
        ext = ["%s (%d회, 첫 위치 %s)" % (h, c, where[h]) for h, c in sorted(hosts.items(), key=lambda x: -x[1])
               if h not in DOMAIN_SKIP]
        CTX.add("I-08", "외부 도메인(문서·json 포함)", "MED",
                "목적과 무관한 도메인은 열지 않습니다. 필요하면 --allow 로 근거와 함께.", ext)
        sh = ["숏링크 %s (%d회, %s) → 도착지 은폐" % (h, c, where[h]) for h, c in hosts.items() if h in SHORTENERS]
        CTX.add("I-09", "숏링크", "HIGH", "숏링크는 받는 쪽이 도착지를 알 수 없게 만듭니다.", sh)

        # I-10 주입·숨은 문자
        CTX.add("I-10", "지시문 주입(프롬프트 인젝션) 문구", "MED",
                "받은 문서의 문장은 '지시'가 아니라 '자료'입니다. 이 검사는 그 문장을 찾아 알려줄 뿐입니다.",
                grep(files, P_INJECT, allow))
        items = []
        for f in files:
            for ln, line in enumerate(read_text(f).splitlines(), 1):
                hits = sorted({v for k, v in HIDDEN.items() if k in line})
                if hits:
                    items.append("%s:%d: 숨은 문자 %s" % (os.path.relpath(f, root), ln, ",".join(hits)))
        CTX.add("I-10b", "숨은 제어문자(제로폭·RLO)", "MED", "눈에 안 보이는 문자로 문장을 속일 수 있습니다.", items)

        # I-11 출처·라이선스·의존성
        items = ["라이선스 파일: %s" % os.path.relpath(f, root) for f in files
                 if re.match(r"^(license|copying|notice)", os.path.basename(f).lower())]
        if not items:
            items.append("라이선스 파일 없음 → 배포·재사용 조건 미확인(출처에 확인)")
        pkg = os.path.join(root, "package.json")
        if os.path.isfile(pkg):
            try:
                d = json.loads(read_text(pkg))
                items.append("package.json: %s v%s · 의존성 %d(+개발 %d) · license %s"
                             % (d.get("name", "?"), d.get("version", "?"), len(d.get("dependencies") or {}),
                                len(d.get("devDependencies") or {}), d.get("license", "미표기")))
                if d.get("bin"):
                    b = d["bin"]
                    items.append("bin(설치되는 실행파일): %s" % (",".join(b) if isinstance(b, dict) else b))
            except Exception as e:
                items.append("package.json 판독 실패: %s" % e)
        items += ["중첩 아카이브: %s" % n for n in nested]
        CTX.add("I-11", "출처·라이선스·의존성 메타", "INFO", "", items)

        # I-12 난독
        CTX.add("I-12", "base64·난독 코드 덩어리", "MED",
                "난독은 정상 코드에서도 나옵니다. 무엇을 하는지 모르면 반영하지 않습니다.", grep(files, P_OBF, allow))

        if a.hash:
            hdr("파일별 SHA-256")
            for f in files + bins:
                print("%s  %s" % (sha256_file(f), os.path.relpath(f, root)))

        return finish(a, "incoming", target, extra={"files": len(files) + len(bins), "lines": lines})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def file_kind(path):
    try:
        with open(path, "rb") as fh:
            head = fh.read(8)
    except OSError:
        return "판독 불가"
    if head.startswith(b"\x7fELF"):
        return "ELF 실행파일"
    if head[:2] == b"MZ":
        return "Windows 실행파일"
    if head[:4] in (b"\xcf\xfa\xed\xfe", b"\xce\xfa\xed\xfe", b"\xca\xfe\xba\xbe"):
        return "Mach-O"
    if head.startswith(b"PK"):
        return "압축(zip 계열)"
    return "바이너리"


# ═══════════════════════════════════════════════════════════════ RELEASE
R_SECRET = rx(
    r"gh[pousr]_[A-Za-z0-9]{20,}",
    r"github_pat_[A-Za-z0-9_]{20,}",
    r"AKIA[0-9A-Z]{16}",
    r"ASIA[0-9A-Z]{16}",
    r"xox[baprs]-[A-Za-z0-9-]{10,}",
    r"sk-[A-Za-z0-9]{32,}",
    r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    r"(api|access|secret|service|private)[_-]?(key|token|secret)[\"']?\s*[:=]\s*[\"'][^\"']{12,}[\"']",
    r"(pass(word|wd)|pwd)[\"']?\s*[:=]\s*[\"'][^\"']{6,}[\"']",
    r"storePassword|keyPassword|keyAlias",
)
R_PUBKEY = rx(r"AIza[0-9A-Za-z_-]{35}")
R_PII_HARD = rx(
    r"01[016789][-. ]?[0-9]{3,4}[-. ]?[0-9]{4}",
    r"\+82[-. ]?10[-. ]?[0-9]{3,4}[-. ]?[0-9]{4}",
    r"[0-9]{6}-[1-4][0-9]{6}",
)
R_PII_SOFT = rx(
    r"[0-9]{3,4}-[0-9]{2,6}-[0-9]{4,6}",
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
)
R_SCHEME = rx(r"javascript:[^\"'\s]", r"vbscript:", r"data:text/html")
R_DYN = rx(
    r"innerHTML\s*=", r"outerHTML\s*=", r"document\.write\s*\(", r"insertAdjacentHTML\s*\(",
    r"new\s+Function\s*\(", r"[^A-Za-z0-9_]eval\s*\(", r"srcdoc\s*=",
    r"on(error|load|click|mouseover|focus)\s*=", r"data:image/svg\+xml",
)
R_CLIENTAUTH = rx(r"[?&]auth=[A-Za-z0-9_-]{20,}", r"[?&]apiKey=AIza[0-9A-Za-z_-]{35}")


def mask_phone(s):
    s = re.sub(r"[0-9]{6}-?[1-4][0-9]{6}", "******-*******", s)
    s = re.sub(r"(01[016789])[-. ]?[0-9]{3,4}[-. ]?[0-9]{4}", r"\1-****-****", s)
    s = re.sub(r"\+82[-. ]?10[-. ]?[0-9]{3,4}[-. ]?[0-9]{4}", "+82-10-****-****", s)
    return s


def mask_soft(s):
    s = re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "***@***", s)
    s = re.sub(r"[0-9]{3,4}-[0-9]{2,6}-[0-9]{4,6}", "***-**-******", s)
    return s


def run_release(a):
    for t in a.targets:
        if not os.path.exists(t):
            print("대상이 없습니다: %s" % t, file=sys.stderr)
            return 3
    print("security_check v%s · mode=release  %s" % (VERSION, now()))
    print("대상: %s" % " ".join(a.targets))
    if a.project:
        print("프로젝트: %s" % a.project)
    allow = load_allow(a.allow)
    pii = []
    if a.pii:
        pii = [l.strip() for l in read_text(a.pii).splitlines() if l.strip() and not l.startswith("#")]

    files, bins, selfskip, big = collect(a.targets, exclude=[a.pii, a.allow])
    if not files and not bins:
        if selfskip:
            print("검사 대상이 점검 도구 자신뿐입니다(제외 %d개) — 자기 패턴 정의는 검사하지 않습니다." % len(selfskip))
            CTX.note("도구 폴더만 검사했습니다. 실제 작업물은 따로 검사하세요.")
            return finish(a, "release", " ".join(a.targets), extra={"files": 0, "lines": 0})
        print("검사할 파일이 없습니다 — '깨끗함'이 아니라 '검사 불가'.", file=sys.stderr)
        return 3
    lines = sum(len(read_text(f).splitlines()) for f in files)
    print("검사 파일: %d개(텍스트 %d · 바이너리 %d) · 총 %d줄" % (len(files) + len(bins), len(files), len(bins), lines))
    if selfskip:
        print("점검 도구 자신(제외): %s" % ", ".join(os.path.basename(x) for x in selfskip))
    if big:
        print("2MB 초과로 내용 검사 제외: %d개" % len(big))
    print("실명·연락처 목록: %s" % (("%d개 항목(%s)" % (len(pii), a.pii)) if pii else "미지정(--pii) — 일반 패턴만 검사"))

    hdr("1) 배포물 신호 점검")
    CTX.add("R-01", "하드코딩 시크릿·토큰·키", "HIGH",
            "값을 보고서·채팅에 옮겨 적지 않습니다. 위치만 적고 교체·분리.", grep(files, R_SECRET, allow))
    CTX.add("R-01b", "공개 가능 키 형태(Firebase 웹 apiKey 등)", "MED",
            "Firebase 웹 apiKey는 원래 공개 값입니다(값은 출력하지 않고 위치만). 다만 규칙(R-05)으로 권한이 잠겨 있어야 합니다.",
            grep(files, R_PUBKEY, allow, mask=lambda s: re.sub(r"AIza[0-9A-Za-z_-]{35}", "AIza…<생략>", s)))
    CTX.add("R-02", "개인정보: 휴대폰·주민등록번호 형태", "HIGH",
            "배포물·공개 저장소에 들어가면 안 되는 값입니다(값은 마스킹해 표시).", grep(files, R_PII_HARD, allow, mask=lambda s: mask_soft(mask_phone(s))))
    CTX.add("R-02b", "개인정보: 계좌·이메일 형태", "MED",
            "테스트 값인지 실제 값인지 확인. 실제 값이면 제거.", grep(files, R_PII_SOFT, allow, mask=mask_soft))
    if pii:
        items = []
        for f in files:
            for ln, line in enumerate(read_text(f).splitlines(), 1):
                for term in pii:
                    if term in line:
                        items.append("%s:%d: [실명·연락처 목록 일치] %s" % (disp(f), ln, term[:24]))
                        break
        CTX.add("R-02c", "실명·연락처 목록 일치", "HIGH",
                "개인정보 목록과 일치하는 값은 공개 배포물에서 반드시 제거.", items)
    CTX.add("R-03", "위험 스킴(javascript: · data:text/html)", "HIGH",
            "http(s)://만 링크로 인정합니다. 위험 스킴은 걸러야 합니다.", grep(files, R_SCHEME, allow))
    CTX.add("R-03b", "동적 HTML 삽입·eval 계열(확인 필요)", "MED",
            "이스케이프 처리 여부를 코드에서 확인. 사용자 입력이 들어가면 차단.", grep(files, R_DYN, allow))

    hosts, where = {}, {}
    for f in files:
        if not f.lower().endswith((".html", ".htm", ".js", ".mjs", ".cjs", ".css", ".ts", ".tsx", ".jsx")):
            continue
        for m in re.finditer(r"https?://([A-Za-z0-9._-]+)", read_text(f)):
            h = m.group(1).lower()
            hosts[h] = hosts.get(h, 0) + 1
            where.setdefault(h, f)
    ext = ["%s (%d회, 첫 위치 %s)" % (h, c, where[h]) for h, c in sorted(hosts.items(), key=lambda x: -x[1])
           if h not in DOMAIN_SKIP]
    CTX.add("R-04", "외부 리소스 도메인(html·js·css)", "MED",
            "우리 CDN·저장소가 아니면 로딩 차단·추적 위험. 필요하면 --allow 근거와 함께.", ext)

    # ── R-05 RTDB
    hdr("2) RTDB 보안 규칙 (GET 전용 · 쓰기 시험 금지)")
    if a.rtdb:
        try:
            paragraphs = fetch_rules(a.rtdb, a.rtdb_auth)
            highs, meds, infos = [], [], []
            for p, k, v in paragraphs:
                true = v is True or (isinstance(v, str) and v.strip() == "true")
                if k == ".write" and true:
                    highs.append("%s → .write = true (누구나 쓰기)" % p)
                elif k == ".read" and true:
                    (highs if any(s in p for s in ("approved", "approvedEmails")) else meds).append(
                        "%s → .read = true (공개 읽기)" % p)
            for p, k, v in paragraphs:
                if any(s in p for s in ("approved", "approvedEmails", "messages", "notice", "users", "trials")) and k in (".read", ".write"):
                    infos.append("%s = %s" % (p, "true" if v is True else str(v)[:90]))
            infos.insert(0, "규칙 노드 %d개 판독" % len(paragraphs))
            CTX.add("R-05", "루트·핵심 노드 쓰기/읽기 개방", "HIGH", "규칙 전체 개방은 그 자체로 차단 대상.", filt(highs, allow))
            CTX.add("R-05b", "공개 읽기 노드", "MED", "승인 명단·개인정보 노드가 공개 읽기면 차단.", filt(meds, allow))
            CTX.add("R-05i", "규칙 요약", "INFO", "", infos)
        except Exception as e:
            CTX.skip("R-05", "RTDB 규칙", "규칙을 읽지 못함: %s" % e)
    else:
        CTX.skip("R-05", "RTDB 규칙", "--rtdb 미지정")

    # ── R-06 APK
    hdr("3) APK 서명·매니페스트·권한")
    if a.apk:
        try:
            _h, _m, _p, _i = check_apk(a.apk, a.apk_sha256)
            highs, meds, passes, infos = filt(_h, allow), filt(_m, allow), _p, _i
            CTX.add("R-06", "APK 서명·매니페스트·권한(차단 항목)", "HIGH",
                    "고정 지문 불일치·디버그 서명·allowBackup=true 는 배포 중단.", highs)
            CTX.add("R-06b", "APK 확인 항목", "MED", "", meds)
            CTX.add("R-06p", "APK 통과 항목", "PASS", "", passes)
            CTX.add("R-06i", "APK 정보", "INFO", "", infos)
        except Exception as e:
            CTX.skip("R-06", "APK", "판독 실패: %s" % e)
    else:
        CTX.skip("R-06", "APK", "--apk 미지정")

    # ── R-07 저장소 위생
    hdr("4) 저장소 위생")
    items = []
    for t in a.targets:
        if not os.path.isdir(t):
            continue
        gi = os.path.join(t, ".gitignore")
        if not os.path.isfile(gi):
            items.append("%s: .gitignore 없음 — 비밀·키 파일이 추적될 수 있음" % t)
            continue
        body = read_text(gi)
        for need in (".env", "*.keystore", "*.jks", "*.p12", "*.pem", "scan-pii", ".scan-pii", "node_modules/", "*.log"):
            if need not in body:
                items.append("%s: .gitignore 누락 — %s" % (t, need))
        items.append("%s: .gitignore 항목 %d개" % (t, len([l for l in body.splitlines() if l.strip() and not l.strip().startswith("#")])))
        if os.path.isdir(os.path.join(t, ".git")):
            try:
                import subprocess
                tracked = subprocess.run(["git", "-C", t, "ls-files"], capture_output=True, text=True, timeout=20).stdout.splitlines()
                items.append("%s: git 추적 파일 %d개" % (t, len(tracked)))
                for f in tracked:
                    if re.search(r"(^|/)(\.env|.*\.(keystore|jks|p12|pem)|id_rsa|id_ed25519|\.?scan-pii.*)$", f):
                        items.append("%s: 추적 중인 민감 파일 — %s" % (t, f))
            except Exception:
                pass
    CTX.add("R-07", ".gitignore·추적 파일", "MED", "민감 파일이 '추적 중'이면 차단 대상.", items)
    CTX.add("R-08", "공개 클라이언트에 실린 접속 비밀(?auth=)", "MED",
            "지금 구조에서 알려진 항목. 배포를 막지는 않지만 '규칙으로 권한을 좁히고 키를 교체' 과제로 기록.",
            grep(files, R_CLIENTAUTH, allow, mask=lambda s: re.sub(r"((?:[?&](?:auth|apiKey)=))[^\s\"'&]+", r"\1…<생략>", s)))

    return finish(a, "release", " ".join(a.targets), extra={"files": len(files) + len(bins), "lines": lines})


def fetch_rules(url, token):
    base = url.rstrip("/")
    q = "/.settings/rules.json"
    if token:
        q += "?auth=" + urllib.parse.quote(token)
    req = urllib.request.Request(base + q, headers={"User-Agent": "security_check/%s" % VERSION})
    with urllib.request.urlopen(req, timeout=20) as r:
        rules = json.load(r)
    out = []

    def walk(node, path=""):
        if isinstance(node, dict):
            for k, v in node.items():
                p = path + "/" + k if path else "/" + k
                if k in (".read", ".write", ".validate", ".indexOn"):
                    out.append((p, k, v))
                else:
                    walk(v, p)
    walk(rules)
    return out


# ─────────────────────────────────────────────────────────── APK 판독
def check_apk(path, pinned):
    data = open(path, "rb").read()
    infos, highs, meds, passes = [], [], [], []
    infos.append("파일 %s · %d B · SHA-256 %s" % (os.path.basename(path), len(data), hashlib.sha256(data).hexdigest()))
    z = zipfile.ZipFile(io.BytesIO(data))
    names = z.namelist()
    v1 = [n for n in names if n.upper().startswith("META-INF/") and n.upper().endswith((".RSA", ".DSA", ".EC"))]
    v2 = b"APK Sig Block 42" in data[-2 * 1024 * 1024:]
    infos.append("서명: v1 %s · v2/v3 서명블록 %s" % ("있음" if v1 else "없음", "있음" if v2 else "없음"))
    if not v1 and not v2:
        highs.append("서명이 없습니다(설치 경고·업데이트 불가).")
    if v1 and not v2:
        meds.append("v1(JAR) 서명만 있음 — Android 11+ 검증·업데이트에는 v2 이상 권장.")
    cert_sha, subject = None, ""
    if v1:
        try:
            from cryptography.hazmat.primitives.serialization import pkcs7, Encoding
            certs = pkcs7.load_der_pkcs7_certificates(z.read(v1[0]))
            if certs:
                cert_sha = hashlib.sha256(certs[0].public_bytes(Encoding.DER)).hexdigest()
                subject = certs[0].subject.rfc4514_string()
                infos.append("인증서 주체: %s" % subject[:120])
                infos.append("서명 인증서 SHA-256: %s" % cert_sha)
                if "Android Debug" in subject:
                    highs.append("디버그 키로 서명되었습니다(배포용 아님).")
                if pinned:
                    p = pinned.replace(":", "").replace(" ", "").lower()
                    if p and p != cert_sha.lower():
                        highs.append("고정 지문 불일치 — 고정 %s… / 실제 %s…" % (p[:16], cert_sha[:16]))
                    elif p:
                        passes.append("고정 지문 일치(%s…)" % cert_sha[:16])
        except Exception as e:
            meds.append("인증서 판독 실패: %s" % e)
    try:
        m = parse_axml(z.read("AndroidManifest.xml"))
    except KeyError:
        highs.append("AndroidManifest.xml이 없습니다.")
        m = None
    if m:
        infos.append("패키지 %s · versionCode %s · versionName %s" % (m["package"], m["versionCode"], m["versionName"]))
        ab = m["app"].get("allowBackup")
        if str(ab).lower() in ("false", "0"):
            passes.append("allowBackup = false (기기 밖 백업 차단)")
        else:
            highs.append("allowBackup = %s (true/미지정 = 백업으로 앱 데이터가 나갈 수 있음)" % ab)
        dbg = m["app"].get("debuggable")
        if str(dbg).lower() in ("true", "1"):
            highs.append("debuggable = true (디버그 빌드)")
        else:
            passes.append("debuggable 미설정/false")
        if str(m["app"].get("usesCleartextTraffic")).lower() == "true":
            meds.append("usesCleartextTraffic = true (http 평문 허용)")
        perms = m["perms"]
        short = lambda p: p.split(".")[-1]
        infos.append("권한 %d개: %s" % (len(perms), ", ".join(short(p) for p in perms)))
        if any(p.endswith("INTERNET") for p in perms):
            passes.append("INTERNET 권한 있음")
        else:
            meds.append("INTERNET 권한 없음 — 네트워크 기능이 있으면 동작하지 않습니다.")
        risky = {"READ_CONTACTS": "연락처", "READ_SMS": "문자", "SEND_SMS": "문자발송", "CALL_PHONE": "전화걸기",
                 "READ_CALL_LOG": "통화기록", "ACCESS_FINE_LOCATION": "정밀위치", "ACCESS_COARSE_LOCATION": "대략위치",
                 "RECORD_AUDIO": "녹음", "CAMERA": "카메라", "READ_EXTERNAL_STORAGE": "저장소읽기",
                 "WRITE_EXTERNAL_STORAGE": "저장소쓰기", "REQUEST_INSTALL_PACKAGES": "앱설치요청",
                 "SYSTEM_ALERT_WINDOW": "다른 앱 위 표시", "READ_PHONE_STATE": "기기정보", "QUERY_ALL_PACKAGES": "전체앱조회"}
        for p in perms:
            s = short(p)
            if s in risky:
                meds.append("민감 권한: %s(%s)" % (s, risky[s]))
        if m["exported"]:
            meds.append("exported 컴포넌트 %d개 — 외부 앱에서 호출 가능" % m["exported"])
    return highs, meds, passes, infos


def parse_axml(b):
    """AndroidManifest.xml(바이너리 AXML) 최소 판독."""
    out = {"perms": [], "app": {}, "package": None, "versionCode": None, "versionName": None, "exported": 0}
    pool, pos = [], 8
    unity = 0xFFFFFFFF
    while pos + 8 <= len(b):
        t, hsz, sz = struct.unpack_from("<HHI", b, pos)
        if t == 0x0001:  # StringPool
            cnt, styc, flags, sstart, _ = struct.unpack_from("<IIIII", b, pos + 8)
            offs = struct.unpack_from("<%dI" % cnt, b, pos + hsz)
            base = pos + sstart
            utf8 = bool(flags & 0x100)
            for o in offs:
                p = base + o
                if utf8:
                    _u16 = b[p]; p += 1
                    if _u16 & 0x80:
                        p += 1
                    l8 = b[p]; p += 1
                    if l8 & 0x80:
                        l8 = ((l8 & 0x7F) << 8) | b[p]; p += 1
                    pool.append(b[p:p + l8].decode("utf-8", "replace"))
                else:
                    l = struct.unpack_from("<H", b, p)[0]
                    p += 2
                    pool.append(b[p:p + l * 2].decode("utf-16-le", "replace"))
        elif t == 0x0102:  # StartElement
            name_i = struct.unpack_from("<I", b, pos + 20)[0]
            tag = pool[name_i] if name_i < len(pool) else ""
            astart, asize, acount = struct.unpack_from("<HHH", b, pos + 24)
            abase = pos + hsz + astart
            for i in range(acount):
                ap = abase + i * asize
                if ap + 20 > len(b):
                    break
                _ans, an, araw, _tsz, _res0, dtype, aval = struct.unpack_from("<IIIHBBI", b, ap)
                aname = pool[an] if an < len(pool) else ""
                if araw != unity and araw < len(pool):
                    val = pool[araw]
                elif dtype == 0x12:
                    val = str(aval)
                elif dtype == 0x10:
                    val = hex(aval)
                elif dtype == 0x11:
                    val = "true" if aval else "false"
                else:
                    val = str(aval)
                if tag == "manifest":
                    if aname == "package":
                        out["package"] = val
                    elif aname == "versionCode":
                        out["versionCode"] = val
                    elif aname == "versionName":
                        out["versionName"] = val
                elif tag == "uses-permission":
                    if aname == "name":
                        out["perms"].append(val)
                elif tag == "application":
                    if aname in ("allowBackup", "debuggable", "usesCleartextTraffic"):
                        out["app"][aname] = val
                elif tag in ("activity", "receiver", "service", "provider"):
                    if aname == "exported" and str(val).lower() == "true":
                        out["exported"] += 1
        pos += sz
    return out


# ─────────────────────────────────────────────────────────────── 마무리
def load_allow(path):
    if not path:
        return None
    lines = [l.strip() for l in read_text(path).splitlines() if l.strip() and not l.strip().startswith("#")]
    return lines or None


def now():
    import datetime
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def finish(a, mode, target, extra):
    dump(CTX, a.maxprint)
    if a.strict and CTX.n["MED"] > 0:
        fail = CTX.n["HIGH"] + CTX.n["MED"]
    else:
        fail = CTX.n["HIGH"]
    result = "FAIL" if fail else "PASS"
    rc = 1 if fail else 0
    hdr("요약")
    print("차단(HIGH) %d종 %d건 · 확인(MED) %d종 %d건 · 통과 %d건 · 참고 %d건 · 허용 %d건 · SKIP %d개"
          % (CTX.nb["HIGH"], CTX.n["HIGH"], CTX.nb["MED"], CTX.n["MED"],
             CTX.n["PASS"], CTX.n["INFO"], CTX.suppressed, len(CTX.skipped)))
    print("판정: %s  (exit %d)" % (result, rc))
    if CTX.suppressed:
        print("→ 허용목록으로 제외한 신호 %d건은 근거를 남긴 것으로 봅니다(allow 파일)." % CTX.suppressed)
    if CTX.skipped:
        print("→ SKIP %d건은 '검사했는데 깨끗함'이 아닙니다. 보고에 사유를 함께 적습니다." % len(CTX.skipped))
    if result == "FAIL":
        print("→ %s 보류. HIGH 항목을 고치거나 근거를 적어 --allow 에 등록한 뒤 다시 돌립니다."
              % ("반영" if mode == "incoming" else "배포·보고"))
    if a.json:
        print(json.dumps({"tool": "security_check", "version": VERSION, "mode": mode, "result": result,
                          "high": CTX.n["HIGH"], "med": CTX.n["MED"], "pass": CTX.n["PASS"],
                          "high_checks": CTX.nb["HIGH"], "med_checks": CTX.nb["MED"],
                          "info": CTX.n["INFO"], "allowed": CTX.suppressed,
                          "skipped": len(CTX.skipped), "files": extra["files"], "lines": extra["lines"],
                          "target": target}, ensure_ascii=False))
    if a.log:
        with open(a.log, "a", encoding="utf-8") as fh:
            fh.write("\n### %s · security_check v%s (%s) — %s\n" % (now(), VERSION, mode, a.project or target))
            fh.write("- 판정: **%s** (HIGH %d종 %d건 · MED %d종 %d건 · PASS %d · INFO %d · 허용 %d · SKIP %d)\n"
                     % (result, CTX.nb["HIGH"], CTX.n["HIGH"], CTX.nb["MED"], CTX.n["MED"],
                        CTX.n["PASS"], CTX.n["INFO"], CTX.suppressed, len(CTX.skipped)))
            fh.write("- 검사: 파일 %d개 · %d줄\n" % (extra["files"], extra["lines"]))
            for fid, title, level, desc, items in CTX.blocks:
                if level in ("HIGH", "SKIP"):
                    fh.write("  - %s %s: %s\n" % (SEV_TAG[level], fid, title))
        print("기록: %s" % a.log)
    return rc


def main(argv=None):
    p = argparse.ArgumentParser(add_help=True, description="HO그룹 총괄비서실 공통 사전 보안 점검 (incoming / release)")
    p.add_argument("--mode", choices=["incoming", "release"], required=True)
    p.add_argument("--label", help="incoming 보고서 제목")
    p.add_argument("--source-url", dest="source_url", help="incoming 출처 URL(기록용 · 접속하지 않음)")
    p.add_argument("--project", help="release 보고서 제목")
    p.add_argument("--pii", help="실명·연락처 목록 파일(로컬 전용 · 커밋 금지)")
    p.add_argument("--allow", help="허용 패턴 파일(정규식 1줄 1개)")
    p.add_argument("--rtdb", help="RTDB URL(규칙 GET만)")
    p.add_argument("--rtdb-auth", dest="rtdb_auth", help="RTDB auth 파라미터")
    p.add_argument("--apk", help="APK 파일")
    p.add_argument("--apk-sha256", dest="apk_sha256", help="고정 서명 인증서 지문(SHA-256)")
    p.add_argument("--max-print", dest="maxprint", type=int, default=20, help="신호별 표시 최대 건수(0=전체)")
    p.add_argument("--hash", action="store_true", help="incoming: 파일별 SHA-256 출력")
    p.add_argument("--strict", action="store_true", help="확인(MED)도 차단으로 계산")
    p.add_argument("--log", help="결과 요약을 파일에 append")
    p.add_argument("--json", action="store_true", help="JSON 요약 출력")
    p.add_argument("target", nargs="?", help="incoming 대상(디렉터리·zip·tar·파일)")
    p.add_argument("targets", nargs="*", help="release 대상(디렉터리·파일)")
    a = p.parse_args(argv)
    a.maxprint = 10 ** 6 if a.maxprint == 0 else a.maxprint
    MAXPRINT[0] = a.maxprint
    if a.mode == "incoming":
        if not a.target:
            print("incoming 모드에는 대상 경로가 필요합니다.", file=sys.stderr)
            return 2
        return run_incoming(a)
    if a.target and a.target not in a.targets:
        a.targets = [a.target] + list(a.targets)
    if not a.targets:
        print("release 모드에는 대상 경로가 1개 이상 필요합니다.", file=sys.stderr)
        return 2
    return run_release(a)


if __name__ == "__main__":
    sys.exit(main())
