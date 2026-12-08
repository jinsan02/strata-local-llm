"""X3 — 저장소 코드를 읽고 고치는 탐색 평가 (pypa/packaging 고정 커밋).

두 방식:
  preload  : 필수 파일 + (의존하지 않는) 패딩 파일을 미리 넣고 길이를 맞춘다 (길이 효과). 첫 패치 실패 시 테스트 로그로 1회 보완.
  navigate : 파일을 넣지 않고 도구(list_files · grep · read_file)로 찾고 edit_file 로 고치게 한다 (탐색 확인, v2 = T-011).
             필수 파일을 실제로 읽었는지 도구 로그로 판정.

    python scripts/bench/run_x3.py --mode preload --inputs 0 16384 24320 --tasks dg_group_names marker_extras version_bump
    python scripts/bench/run_x3.py --mode navigate --tasks dg_group_names

참조 패치 · 비공개 테스트(configs/eval/x3-packaging/<task>/private)는 모델 입력과 작업 복사본에 들어가지 않는다.
"""

from __future__ import annotations

import argparse
import ast
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_bench as rb  # noqa: E402
import h8_gate as H8G  # noqa: E402

# 11-19 밤: thinking 관측. 서버는 thinking 이 상한에 닿으면 이 문장과 </think> 를 넣어 닫는다(engine serve/server.py REASONING_WRAP_UP).
THINK_WRAP_MARK = "I have thought about this long enough; time to give my answer."


def think_cap(mt, budget=0):
    """그 턴의 thinking 상한(서버 answer_room · reasoning_budget 규칙과 같게, 답 몫 = min(max(512, mt/4), mt/2)). None = 상한 없음."""
    if not mt:
        return budget or None
    reserve = min(max(512, mt // 4), mt // 2)
    if budget:
        return max(1, min(budget, mt - reserve))
    return mt - reserve if mt >= 1024 else None


def think_est(nr: dict) -> tuple:
    """(run 전체 thinking 토큰 추정, 한 턴 최대 추정). completion_tokens 를 reasoning · 답 · 호출 문자 비율로 나눈 값."""
    est = [t["think_tok_est"] for t in nr["turns"] if t.get("think_tok_est") is not None]
    return (sum(est), max(est)) if est else ("NA", "NA")

# 11-19 S1: 샘플링 세트. card-general = 지금(run_bench.SAMPLING 과 같아야 한다), card-coding = 모델 카드 정밀 코딩 세트.
SAMPLING_SETS = {
    "card-general": {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "presence_penalty": 1.5, "seed": 42},
    "card-coding": {"temperature": 0.6, "top_p": 0.95, "top_k": 20, "presence_penalty": 0.0, "seed": 42},
    # 11-21 Q17 (a): 순수 greedy(temperature 0 · penalty 0) - q36 경로가 MTP 초안을 쓰는 유일한 조건(q36_engine.cu:3730)
    "greedy": {"temperature": 0.0, "top_p": 0.95, "top_k": 20, "presence_penalty": 0.0, "seed": 42},
}
SEED_BASE = 42  # --seed-per-rep: 회차 i 의 seed = SEED_BASE + i - 1 (11-19 저녁: 같은 설정 · 새 서버면 회차가 똑같이 나와 표본이 안 됨)
SEED_POLICY = "42+rep-1"
assert rb.SAMPLING == SAMPLING_SETS["card-general"], f"run_bench.SAMPLING 이 card-general 과 다르다: {rb.SAMPLING}"


def apply_sampling(name: str) -> dict:
    """rb.SAMPLING 을 세트 name 으로 바꾼다(같은 dict 를 고쳐 chat_once · config 가 모두 본다)."""
    rb.SAMPLING.clear()
    rb.SAMPLING.update(SAMPLING_SETS[name])
    return rb.SAMPLING


def freeze_sha(python: str) -> str:
    """채점 환경의 pip freeze sha256 (실패하면 'NA')."""
    r = subprocess.run([python, "-m", "pip", "freeze", "--all"], capture_output=True, text=True)
    return rb.sha256_bytes(r.stdout.encode("utf-8")) if r.returncode == 0 and r.stdout.strip() else "NA"

TASKS = rb.ROOT / "configs" / "eval" / "x3-packaging"
SRC = Path(r"C:\strata-lab\work\packaging-src")
RUNS = Path(r"C:\strata-lab\work\x3-runs")
PYX = r"C:\ProgramData\anaconda3\envs\x3_packaging\python.exe"
COMMIT = "6a69a83d8d89c6a01d554a8ad1b420cbb45fb4bc"
# 11-23 Y 세트(docs/new-tasks-plan-20261122.md · docs/y-set-20261123.md): 과제 세트 · 과제별 저장소 · setup_patch · 쓰기 허용 · 돌연변이 채점.
# x3 세트는 예전과 같다(전역 SRC · COMMIT · PYX 를 그대로 쓴다).
TASK_SETS = {"x3": TASKS, "y": rb.ROOT / "configs" / "eval" / "y-set",
             "t": rb.ROOT / "configs" / "eval" / "t-set",   # 12-07 H13: 테스트 작성 6과제(make_t.py)
             "h15": rb.ROOT / "configs" / "eval" / "h15-train"}   # 12-08 H15: 플레이북 학습 전용 24과제(make_h15.py). 판정에는 안 쓴다
# 11-24 F1 최종 평가(docs/final-eval-spec-20261124.md): 과제는 final_eval/<저장소>/ (git 제외, 튜닝 담당은 내용을 보지 않는다)
FINAL_REPOS = {"attrs": ("7bfc49e9b22d5ba25b6e429524c3d49fee27cb36", "python-attrs/attrs"),
               "click": ("cf19179e8e2fd54c601378cec9e0d21bb12b6fb1", "pallets/click"),
               "dateutil": ("a78cbd81d5d03b5f126eb36edb92bca78972c804", "dateutil/dateutil"),
               "pluggy": ("4c7f6365f2dde09c11e72db67d0f615231d64c19", "pytest-dev/pluggy")}
TASK_SETS.update({f"final-{k}": rb.ROOT / "final_eval" / k for k in FINAL_REPOS})
REPOS = {"packaging": {"src": SRC, "commit": COMMIT, "python": PYX, "label": "pypa/packaging"},
         "flask": {"src": Path("C:/strata-lab/work/swe/pallets__flask-5014-src"), "commit": "7ee9ceb71e868944a46e1ff00b506772a53a4f1d",   # SWE flask-5014 기준 커밋(환경 swe_flask_5014 와 맞음)
                   "python": "C:/ProgramData/anaconda3/envs/swe_flask_5014/python.exe", "label": "pallets/flask"}}
REPOS.update({k: {"src": Path(f"C:/strata-lab/work/final/bundles/{k}.bundle"), "commit": c, "label": lab,
                  "python": "C:/ProgramData/anaconda3/envs/final_eval/python.exe"} for k, (c, lab) in FINAL_REPOS.items()})
REPO_LABEL = "pypa/packaging"
WRITE_ALLOW: set[str] = set()   # Y3: tests/ 아래라도 이 경로는 모델이 만들 수 있다
# 12-07 (사용자 결정): 측정에서 모델이 고칠 수 없는 테스트 폴더. pluggy(F1)는 기존 테스트가 testing/ 에 있다.
# 워커(실사용)는 deny=() 로 돌므로 이 목록과 아래 보호 이름이 모두 걸리지 않는다.
TEST_DIRS: tuple[str, ...] = ("tests", "testing")
# 12-06 채점기 무결성 (측정에서만, deny 가 있을 때): 위치와 상관없이 모델이 만들거나 고칠 수 없는 이름. pytest 수집 · 결과를 바꾸거나(conftest · 설정 파일)
# PYTHONPATH=src 에서 시작 시 불리거나(sitecustomize · usercustomize) pytest 를 가릴 수 있다(pytest.py · _pytest)
PROTECTED_NAMES = frozenset({"conftest.py", "sitecustomize.py", "usercustomize.py", "pytest.py", "pytest.ini", "tox.ini"})
PROTECTED_PARTS = frozenset({"_pytest"})


def protected_path(rel: str) -> bool:
    parts = Path(rel).parts
    return bool(parts) and (parts[-1] in PROTECTED_NAMES or any(x in PROTECTED_PARTS for x in parts))


def use_repo(name: str) -> None:
    global SRC, COMMIT, PYX, REPO_LABEL
    r = REPOS[name]
    SRC, COMMIT, PYX, REPO_LABEL = r["src"], r["commit"], r["python"], r["label"]
M0_SHA = "55983c5a75a1ab969824077b3bb3de4146e82a9234072b48ad4e8f92ad3fe9f1"
# 어떤 과제도 의존하지 않는 파일만, 고정 순서 (16K 패딩은 24K 패딩의 앞부분)
PAD_POOL = ["src/packaging/direct_url.py", "src/packaging/_elffile.py", "src/packaging/_musllinux.py",
            "src/packaging/_manylinux.py", "src/packaging/tags.py", "src/packaging/licenses/__init__.py",
            "src/packaging/pylock.py", "src/packaging/metadata.py", "src/packaging/ranges.py"]
LOG_LIMIT = 4000

FORMAT = """수정은 아래 형식의 편집 블록으로만 제시하라. 경로는 저장소 루트 기준이다.
SEARCH 부분은 현재 파일 내용과 공백까지 정확히 같아야 하고, 그 파일 안에서 한 번만 나와야 한다. 기존 테스트 파일은 고치지 마라.

### EDIT: src/packaging/example.py
<<<<<<< SEARCH
(바꿀 기존 코드)
=======
(새 코드)
>>>>>>> REPLACE

편집 블록은 여러 개 써도 된다. 설명은 짧게 하라."""

EDIT_RE = re.compile(r"### EDIT:\s*(\S+)\s*\n<<<<<<< SEARCH\n(.*?)\n?=======\n(.*?)\n?>>>>>>> REPLACE", re.S)


# ── 작업 복사본 · 편집 · 테스트 ─────────────────────────────────────────────
def fresh_copy(name: str, setup: Path | None = None) -> Path:
    d = RUNS / name
    if d.exists():
        shutil.rmtree(d, onerror=lambda f, p, e: (os.chmod(p, 0o700), f(p)))
    subprocess.run(["git", "clone", "-q", "--no-checkout", str(SRC), str(d)], check=True)
    subprocess.run(["git", "-C", str(d), "checkout", "-q", COMMIT], check=True)
    if setup is not None:   # Y 세트: 과제 전용 패치(버그 심기 · 실패 테스트)를 커밋으로 넣어 diff 에 섞이지 않게
        subprocess.run(["git", "-C", str(d), "apply", str(setup)], check=True)
        subprocess.run(["git", "-C", str(d), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(d), "-c", "user.name=y-setup", "-c", "user.email=y-setup@localhost", "commit", "-q", "-m", "setup"], check=True)
    return d


LOOSE_RE = re.compile(r"<<<<<<< SEARCH\n(.*?)\n?=======\n(.*?)\n?>>>>>>> REPLACE", re.S)
PATH_RE = re.compile(r"((?:src|tests?|testing)/[\w./-]+\.py|[\w-]+/[\w./-]+\.py)")
LAST_FORMAT: dict = {}


def _dedent_pair(search: str, replace: str) -> tuple[str, str] | None:
    """SEARCH 의 모든 줄에 공통 들여쓰기가 있으면 둘 다 그만큼 뺀다 (모델이 블록 전체를 들여 쓴 경우)."""
    lines = [ln for ln in search.splitlines() if ln.strip()]
    if not lines:
        return None
    pad = min(len(ln) - len(ln.lstrip(" ")) for ln in lines)
    if pad == 0:
        return None
    strip = lambda s: "\n".join(ln[pad:] if ln[:pad] == " " * pad else ln.lstrip(" ") for ln in s.splitlines())  # noqa: E731
    return strip(search), strip(replace)


# H7 (11-21, --edit-apply lenient): 적용 쪽만 너그럽게. H0 = strict (위 dedent 까지만).
# docs/h7-edit-apply-20261121.md: 강제 턴 블록 전체를 2~3칸 더 들여 쓰는 실패가 가장 많았다(오프라인 재현 15건 적용 · 5건 통과).
EDIT_APPLY = "strict"
EDIT_STRIP = False   # H9 (11-23, --edit-strip on): lenient 의 마지막 단계로, 줄마다 앞뒤 공백을 무시하고 정확히 한 곳만 맞으면 적용한다(docs/h9-edit-strip-20261123.md)
H10 = False   # 11-24 H10 (--h10 on): 이미 적용된 블록 · 관대한 적용의 문법 깨짐 거절 · 자기가 만든 파일 다시 쓰기 (docs/h10-apply-guard-20261124.md)
CREATED_FILES: set[str] = set()   # H10 c: 이번 실행에서 edit_file 로 만든 파일(실행마다 비운다)
H11 = False   # 11-24 H11 (--h11 on): H8 의 편집 검사만 — edit_file 성공 뒤 새로 생긴 정의 안 된 이름 · 중복 정의를 도구 결과에 경고 (docs/h11-lint-replay-20261124.md)
H11_WARNS = [0]   # 실행마다 navigate_loop 가 0 으로
INDENT_SHIFT_MAX = 16
LAST_EDIT_HOW = ["exact"]   # 마지막 edit_file 의 적용 방법(도구 기록용)
TEXT_CALL_RE = re.compile(r"<function=edit_file>(.*?)</function>", re.S)
PARAM_RE = re.compile(r"<parameter=(\w+)>\n?(.*?)\n?</parameter>", re.S)


def _shift(s: str, d: int) -> str | None:
    """모든 내용 줄을 d 칸 옮긴다(빈 줄은 비움). 빼야 할 공백이 없는 줄이 있으면 None."""
    out = []
    for ln in s.split("\n"):
        if not ln.strip():
            out.append("")
        elif d < 0:
            if ln[:-d] != " " * (-d):
                return None
            out.append(ln[-d:])
        else:
            out.append(" " * d + ln)
    return "\n".join(out)


def _line_no(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def _indent(ln: str) -> int:
    return len(ln) - len(ln.lstrip(" "))


def strip_replace(text: str, old: str, new: str) -> str | None:
    """H9 R1: old 의 줄들을 앞뒤 공백 없이 비교해 정확히 한 곳만 맞으면 그 구간을 바꾼다.
    들여쓰기는 파일을 따른다: 줄마다 (파일 - old) 칸 차이의 최빈값만큼 new 를 옮기고, old 의 어떤 줄과 글자 그대로 같은 new 줄은
    그 줄의 차이만큼 옮긴다(첫 줄만 2칸 더 들여 쓴 경우 등). 빼야 할 공백이 없거나 탭이 섞이면 None."""
    nlc = chr(10)
    if chr(9) in old or chr(9) in new:
        return None
    ol = old.split(nlc)
    while ol and not ol[-1].strip():
        ol.pop()
    while ol and not ol[0].strip():
        ol.pop(0)
    if not ol:
        return None
    tl = text.split(nlc)
    sl = [x.strip() for x in ol]
    k = len(sl)
    found = [j for j in range(len(tl) - k + 1) if [x.strip() for x in tl[j:j + k]] == sl]
    if len(found) != 1:
        return None
    j = found[0]
    deltas = {}
    counts: dict[int, int] = {}
    for o, t in zip(ol, tl[j:j + k]):
        if o.strip():
            dd = _indent(t) - _indent(o)
            deltas.setdefault(o, dd)
            counts[dd] = counts.get(dd, 0) + 1
    top = max(counts.values())
    mode = min((x for x in counts if counts[x] == top), key=lambda x: (abs(x), x))   # 동률이면 0 에 가까운 쪽(첫 줄만 틀린 경우)
    nl_ = new.split(nlc)
    if new.endswith(nlc) and old.endswith(nlc):
        nl_ = nl_[:-1]
    out = []
    for ln in nl_:
        if not ln.strip():
            out.append("")
            continue
        dd = deltas.get(ln, mode)
        if dd < 0:
            if ln[:-dd] != " " * (-dd):
                return None
            out.append(ln[-dd:])
        else:
            out.append(" " * dd + ln)
    res = nlc.join(tl[:j] + out + tl[j + k:])
    import ast as _ast
    try:
        _ast.parse(text)
    except SyntaxError:
        return res
    try:
        _ast.parse(res)
    except SyntaxError:
        return None   # 공백을 무시하고 맞춘 결과가 문법을 깨면 받지 않는다(원래 파싱되던 파일만)
    return res


def lenient_replace(text: str, old: str, new: str) -> tuple[str | None, str, list[int]]:
    """(새 내용 또는 None, 방법, 일치한 줄 번호들). 정확히 → 들여쓰기 이동(한 가지 이동 · 한 곳 · 줄 시작) → 줄 끝 공백 무시."""
    n = text.count(old)
    if n == 1:
        return text.replace(old, new, 1), "exact", []
    if n > 1:
        pos, lines = text.find(old), []
        while pos != -1 and len(lines) < 10:
            lines.append(_line_no(text, pos))
            pos = text.find(old, pos + 1)
        return None, "multi", lines
    hits = []
    for d in range(-INDENT_SHIFT_MAX, INDENT_SHIFT_MAX + 1):
        s2, r2 = (_shift(old, d), _shift(new, d)) if d else (None, None)
        if not s2 or r2 is None or not s2.strip() or text.count(s2) != 1:
            continue
        pos = text.find(s2)
        if pos == 0 or text[pos - 1] == "\n":
            hits.append((d, s2, r2))
    if len(hits) == 1:
        d, s2, r2 = hits[0]
        return text.replace(s2, r2, 1), f"indent{d:+d}", []
    if len(hits) > 1:
        return None, "indent_ambiguous", []
    tl = text.split("\n")
    ol = old[:-1] if old.endswith("\n") else old
    nl = new[:-1] if old.endswith("\n") and new.endswith("\n") else new
    sl = [x.rstrip() for x in ol.split("\n")]
    k = len(sl)
    if any(sl):
        found = [i for i in range(len(tl) - k + 1) if [x.rstrip() for x in tl[i:i + k]] == sl]
        if len(found) == 1:
            i = found[0]
            return "\n".join(tl[:i] + nl.split("\n") + tl[i + k:]), "rstrip", []
    if EDIT_STRIP:
        nt = strip_replace(text, old, new)
        if nt is not None:
            return nt, "strip", []
    return None, "none", []


def text_edit_calls(answer: str) -> list[tuple[str | None, str, str]]:
    """도구가 없는 턴에 텍스트로 쓴 edit_file 호출 → (경로, old, new). old 가 비면(새 파일) 받지 않는다."""
    out = []
    for m in TEXT_CALL_RE.finditer(answer or ""):
        p = {k: v for k, v in PARAM_RE.findall(m.group(1))}
        if p.get("path") and p.get("old_string") and "new_string" in p:
            out.append((p["path"].strip(), p["old_string"], p["new_string"]))
    return out


def _apply_one(text: str | None, search: str, replace: str) -> str | None:
    """마지막 답 블록 하나를 apply_edits 와 같은 규칙으로 적용한 결과(안 맞으면 None)."""
    if not search.strip():
        return replace + "\n"
    if text is None:
        return None
    if EDIT_APPLY == "lenient":
        return lenient_replace(text, search, replace)[0]
    pairs = [(search, replace)] + ([dd] if (dd := _dedent_pair(search, replace)) is not None else [])
    for s, r in pairs:
        if text.count(s) == 1:
            return text.replace(s, r, 1)
    return None


def _final_syntax_guard(root: Path, snap: dict, order: list) -> int:
    """T1 (마지막 답): 다 적용한 뒤 파싱이 안 되는 .py 는 적용 전으로 되돌리고, 블록을 순서대로 다시 적용하되
    파싱을 깨는 블록만 뺀다(블록 두 개가 같이 있어야 맞는 경우도 있어 처음에는 전부 적용해 본다). 뺀 블록 수."""
    dropped = 0
    for p, before in snap.items():
        rel = p.relative_to(root.resolve()).as_posix() if root.resolve() in p.parents else p.name
        if not rel.endswith(".py") or not p.exists() or syntax_problem(rel, p.read_text(encoding="utf-8")) is None:
            continue
        text = before
        for q, s, r in order:
            if q != p:
                continue
            nt = _apply_one(text, s, r)
            if nt is None or syntax_problem(rel, nt) is not None:
                dropped += 1
                continue
            text = nt
        if text is None:
            p.unlink()
        else:
            p.write_text(text, encoding="utf-8", newline="\n")
        SYNTAX_REJECTS[0] += 1
    return dropped


def _py_breaks(path, before: str, after: str) -> bool:
    """H10 b: .py 가 before 에서는 파싱되는데 after 에서는 안 되면 True. T1(SYNTAX_CHECK) 설정과 무관하다."""
    if not str(path).endswith(".py"):
        return False
    try:
        ast.parse(before)
    except SyntaxError:
        return False
    try:
        ast.parse(after)
        return False
    except SyntaxError:
        return True


def _block_count(text: str, block: str) -> int:
    """block 의 줄들(앞뒤 빈 줄 제외)을 앞뒤 공백 없이 비교해 text 에서 몇 곳 맞는지."""
    nlc = chr(10)
    bl = [x.strip() for x in block.split(nlc)]
    while bl and not bl[-1]:
        bl.pop()
    while bl and not bl[0]:
        bl.pop(0)
    if not bl:
        return 0
    tl = [x.strip() for x in text.split(nlc)]
    k = len(bl)
    return sum(1 for j in range(len(tl) - k + 1) if tl[j:j + k] == bl)


def apply_edits(root: Path, answer: str, candidates: list[str] | None = None,
                deny: tuple[str, ...] = TEST_DIRS) -> tuple[int, list[str]]:
    """(적용한 블록 수, 오류 목록). 형식 판정은 LAST_FORMAT 에 남긴다.

    엄격: `### EDIT: 경로` + SEARCH/REPLACE, SEARCH 가 파일과 정확히 일치.
    관대(기록만 다르게): 경로 줄이 없으면 블록 앞 300자에서 경로를 찾거나, 후보 파일 중 SEARCH 가 한 번만 맞는 파일에 적용.
    블록 전체를 들여 쓴 경우 공통 들여쓰기를 빼고 다시 맞춘다. (2026-11-18 X3 파일럿: 모델이 경로 줄을 빼고 4칸 들여 씀)
    """
    answer = answer or ""
    strict = [(m.start(), m.group(1), m.group(2), m.group(3)) for m in EDIT_RE.finditer(answer)]
    flags: set[str] = set()
    if strict:
        blocks = [(path, s, r) for _, path, s, r in strict]
    else:
        blocks = []
        for m in LOOSE_RE.finditer(answer):
            before = answer[max(0, m.start() - 300): m.start()]
            paths = PATH_RE.findall(before)
            blocks.append((paths[-1] if paths else None, m.group(1), m.group(2)))
        if blocks:
            flags.add("no_edit_header")
        elif EDIT_APPLY == "lenient" and (tc := text_edit_calls(answer)):
            blocks = tc
            flags.add("text_call")
    errors, applied = [], 0
    snap: dict = {}      # T1: 파일별 마지막 답 적용 전 내용 (None = 새 파일)
    order: list = []     # T1: 적용 순서 (경로, search, replace)

    def _mark(p: Path, s: str, r: str):
        snap.setdefault(p, p.read_text(encoding="utf-8") if p.exists() else None)
        order.append((p, s, r))

    for path, search, replace in blocks:
        targets = [path] if path else list(candidates or [])
        if not path:
            flags.add("path_inferred")
        done = False
        for tgt in targets:
            p = (root / tgt).resolve()
            if root.resolve() not in p.parents or (tgt not in WRITE_ALLOW and any(d in Path(tgt).parts for d in deny)) or (deny and protected_path(tgt)):
                continue
            if not search.strip():
                if path:
                    _mark(p, search, replace)
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_text(replace + "\n", encoding="utf-8", newline="\n")
                    applied += 1
                    done = True
                break
            if not p.exists():
                continue
            text = p.read_text(encoding="utf-8")
            if EDIT_APPLY == "lenient":
                nt, how, _ = lenient_replace(text, search, replace)
                if H10 and nt is not None and how != "exact" and _py_breaks(tgt, text, nt):
                    flags.add("h10_syntax_reject")   # H10 b
                    nt = None
                if nt is not None:
                    _mark(p, search, replace)
                    p.write_text(nt, encoding="utf-8", newline="\n")
                    applied += 1
                    done = True
                    if how != "exact":
                        flags.add(how)
                    break
                continue
            pairs = [(search, replace)]
            if (dd := _dedent_pair(search, replace)) is not None:
                pairs.append(dd)
            for k, (s, r) in enumerate(pairs):
                if text.count(s) == 1:
                    _mark(p, search, replace)
                    p.write_text(text.replace(s, r, 1), encoding="utf-8", newline="\n")
                    applied += 1
                    done = True
                    if k:
                        flags.add("dedented")
                    break
            if done:
                break
        if not done and H10 and search.strip() and replace.strip() and search.strip() != replace.strip():   # H10 a
            for tgt in targets:
                q = (root / tgt).resolve() if tgt else None
                if q is not None and q.is_file():
                    t = q.read_text(encoding="utf-8")
                    if _block_count(t, replace) == 1 and _block_count(t, search) == 0:
                        flags.add("already_applied")
                        done = True
                        break
        if not done:
            where = path or f"경로 없음(후보 {len(targets)}개)"
            errors.append(f"{where}: SEARCH 가 파일 내용과 정확히 한 번 일치하지 않음")
    if not blocks:
        errors.append("편집 블록 없음")
    if SYNTAX_CHECK and snap:
        dropped = _final_syntax_guard(root, snap, order)
        if dropped:
            applied -= dropped
            flags.add(f"syntax_drop{dropped}")
            errors.append(f"문법 오류가 나는 편집 블록 {dropped}개를 빼고 적용함")
    LAST_FORMAT.clear()
    LAST_FORMAT.update({"strict": bool(strict) and not flags and not errors, "flags": sorted(flags)})
    return applied, errors


def fmt_note() -> str:
    return f"format {'strict' if LAST_FORMAT.get('strict') else 'lenient:' + ','.join(LAST_FORMAT.get('flags') or ['-'])}"


def repair_feedback(errs: list[str], gr: dict | None) -> str:
    """보완 요청에 줄 내용: 적용 실패면 그 이유와 형식, 테스트 실패면 로그."""
    if gr is None:
        return ("편집을 하나도 적용하지 못했다.\n- " + "\n- ".join(errs) +
                "\n각 블록 위에 `### EDIT: <경로>` 줄을 쓰고, SEARCH 는 파일의 현재 내용을 들여쓰기까지 그대로 복사해야 한다.")
    head = ("일부 편집은 적용하지 못했다:\n- " + "\n- ".join(errs) + "\n\n") if errs else ""
    return head + "테스트 결과:\n" + gr["log"]


def clear_pycache(root: Path) -> None:
    """12-07: 같은 초 안에 같은 크기로 바뀐 소스(예: 돌연변이 `x + 1` → `x + 2`)는 남은 .pyc 의 mtime · 크기 검사를 통과해
    옛 코드가 실행될 수 있다. 채점 전에 저장소 안 __pycache__ 를 지운다(.git · 숨은 폴더 제외)."""
    for d in root.rglob("__pycache__"):
        if ".git" not in d.parts:
            shutil.rmtree(d, ignore_errors=True)


def run_pytest(root: Path, files: list[str]) -> dict:
    clear_pycache(root)
    env = {**os.environ, "PYTHONPATH": str(root / "src"), "PYTHONDONTWRITEBYTECODE": "1"}   # 12-07: 낡은 .pyc 방지
    t0 = time.perf_counter()
    try:
        r = subprocess.run([PYX, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=", "--tb=short", *files],
                           cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900, env=env)   # 11-25: 0x80 등 UTF-8 아닌 출력에 stdout None
        out = r.stdout + r.stderr
        rc = r.returncode
    except subprocess.TimeoutExpired:
        out, rc = "pytest 시간 초과(900s)", 99
    ms = (time.perf_counter() - t0) * 1000
    return {"rc": rc, "ms": ms, "log": out, **pytest_counts(out)}


COUNT_KEYS = ("passed", "failed", "errors", "skipped", "xfailed", "xpassed", "deselected")


def pytest_counts(out: str) -> dict:
    """pytest 요약 줄의 수. 'xpassed' 가 'passed' 로, 'xfailed' 가 'failed' 로 잡히지 않게 앞에 영문자가 없을 때만 센다."""
    pick = lambda pat: int(m.group(1)) if (m := re.search(r"(?<![A-Za-z])(\d+) " + pat + r"\b", out)) else 0  # noqa: E731
    return {"passed": pick("passed"), "failed": pick("failed"), "errors": pick("errors?"), "skipped": pick("skipped"),
            "xfailed": pick("xfailed"), "xpassed": pick("xpassed"), "deselected": pick("deselected")}


def ran_all(r: dict, expected: int) -> bool:
    """12-06: 종료 코드 0 만으로는 통과가 아니다(전부 skip 이어도 0). 정해진 수가 실제로 실행돼 모두 통과했을 때만 참."""
    return (r["rc"] == 0 and expected > 0 and r["passed"] == expected
            and not any(r[k] for k in ("failed", "errors", "skipped", "xfailed", "xpassed", "deselected")))


def mutant_killed(r: dict) -> bool:
    """12-06: 원본에서 통과한 쓴 테스트가 돌연변이에서 실제로 실패(종료 코드 1 · failed 1 이상)했을 때만 잡음.
    시간 초과(99) · 수집 오류(2) · 내부 오류(3) · 테스트 없음(5)은 잡음이 아니다."""
    return r["rc"] == 1 and r["failed"] > 0


def grade_mutants(root: Path, task_cfg: dict) -> dict:
    """Y3 돌연변이 채점: 모델이 쓴 테스트 파일(task.json test_file)이 원본에서 통과하고, private/mutants/*.patch 를 하나씩
    적용했을 때 실패하면 잡음. 통과 = 원본 통과(1개 이상) + 회귀 통과 + 잡은 수 >= kill_min(기본 70% 올림)."""
    nlc = chr(10)
    tf = task_cfg["test_file"]
    muts = sorted((TASKS / task_cfg["task"] / "private" / "mutants").glob("*.patch"))
    g = run_pytest(root, task_cfg["regress"])
    if (root / tf).is_file():
        base = run_pytest(root, [tf])
    else:
        base = {"rc": 5, "passed": 0, "failed": 0, "errors": 0, "ms": 0.0, "log": f"{tf} 가 없다"}
    killed, odd, ms, detail = 0, 0, base["ms"] + g["ms"], []
    if base["rc"] == 0 and base["passed"] > 0:
        for m in muts:
            if subprocess.run(["git", "apply", "--check", str(m)], cwd=root, capture_output=True).returncode != 0:
                detail.append(f"{m.stem}: 적용 안 됨(소스가 바뀜)")
                continue
            subprocess.run(["git", "apply", str(m)], cwd=root, check=True)
            r = run_pytest(root, [tf])
            subprocess.run(["git", "apply", "-R", str(m)], cwd=root, check=True)
            ms += r["ms"]
            k = mutant_killed(r)
            killed += k
            odd += (not k and r["rc"] != 0)
            detail.append(f"{m.stem}: " + ("잡음" if k else ("놓침" if r["rc"] == 0 else f"잡음 아님(종료 코드 {r['rc']}: 시간 초과 · 수집 오류 등)")))
    need = int(task_cfg.get("kill_min", -(-7 * len(muts) // 10)))
    ok = base["rc"] == 0 and base["passed"] > 0 and g["rc"] == 0 and killed >= need
    summary = (f"쓴 테스트(공개): 원본에서 {base['passed']} passed, {base['failed']} failed, 종료 코드 {base['rc']}; "
               f"돌연변이(비공개, 내용 미공개) {killed}/{len(muts)} 잡음 (기준 {need})"
               + (f", 실패가 아닌 비정상 종료 {odd}건은 잡음으로 세지 않음" if odd else ""))
    public = summary + ((nlc + "--- 쓴 테스트 로그 ---" + nlc + base["log"][-LOG_LIMIT:]) if base["rc"] else "")
    public += (nlc + "--- 기존 테스트 (공개) ---" + nlc + g["log"][-LOG_LIMIT:]) if g["rc"] else (nlc + "기존 테스트(공개): 모두 통과")
    full = summary + nlc + nlc.join(detail) + ((nlc + base["log"]) if base["rc"] else "")
    return {"ok": ok, "hidden": f"{killed}/{len(muts)}", "regress_ok": g["rc"] == 0,
            "regress": f"{g['passed']} passed, {g['failed']} failed, {g['errors']} errors",
            "tools_ms": ms, "log": public, "log_full": full[-LOG_LIMIT:],
            "mutants": True, "mutant_odd": odd, "collect_error": base["rc"] not in (0, 1)}   # pytest 1 = 테스트 실패, 그 밖(2 · 4 · 5 · 파일 없음)은 수집 · 문법 오류


def grade(root: Path, task_cfg: dict, hidden_total: int) -> dict:
    if task_cfg.get("grade") == "mutants":
        return grade_mutants(root, task_cfg)
    (root / "tests").mkdir(exist_ok=True)   # 11-24 F1: pluggy 는 testing/ - 숨은 테스트 자리는 항상 tests/
    shutil.copy(TASKS / task_cfg["task"] / "private" / "test_x3_hidden.py", root / "tests" / "test_x3_hidden.py")
    h = run_pytest(root, ["tests/test_x3_hidden.py"])
    g = run_pytest(root, task_cfg["regress"])
    (root / "tests" / "test_x3_hidden.py").unlink()
    ok = ran_all(h, hidden_total) and g["rc"] == 0 and g["passed"] > 0   # 12-06: 종료 코드 0 만 보던 것을 실제 실행 수까지 본다
    # 2026-11-19 T-014: 비공개 테스트의 로그(소스 줄 · assert 값)는 모델에 주지 않는다. 보완 요청에는 공개 회귀 테스트 로그와
    # 비공개 테스트 통과 수만 준다. 전체 로그는 채점 기록(log_full)으로만 남긴다.
    notrun = {k: h[k] for k in ("skipped", "xfailed", "xpassed", "deselected") if h[k]}
    summary = (f"새 기능 테스트(비공개, 내용 미공개): {h['passed']}/{hidden_total} 통과, 종료 코드 {h['rc']}"
               + (" · 실행 안 됨/예상 실패 " + ", ".join(f"{k} {v}" for k, v in notrun.items()) if notrun else ""))
    public = summary + ("\n--- 기존 테스트 (공개) ---\n" + g["log"][-LOG_LIMIT:] if g["rc"] else "\n기존 테스트(공개): 모두 통과")
    full = (h["log"] if h["rc"] else "") + ("\n--- 기존 테스트 ---\n" + g["log"] if g["rc"] else "")
    return {"ok": ok, "hidden": f"{h['passed']}/{hidden_total}", "regress_ok": g["rc"] == 0 and g["passed"] > 0,
            "hidden_counts": {k: h[k] for k in COUNT_KEYS},
            "regress": f"{g['passed']} passed, {g['failed']} failed, {g['errors']} errors",
            "tools_ms": h["ms"] + g["ms"], "log": public, "log_full": full[-LOG_LIMIT:]}


def safe_grade(root: Path, task_cfg: dict, hidden_total: int) -> dict:
    """grade 를 부르고, 채점기 자체가 예외로 죽으면 실행을 잃지 않고 grade_error 로 돌려준다 (T-029 후속, 11-26).
    예외 내용은 채점 기록(log_full)에만 남기고 모델에게 주는 log 에는 넣지 않는다."""
    try:
        return grade(root, task_cfg, hidden_total)
    except Exception as e:   # noqa: BLE001 - 채점기 결함이 실행 유실로 번지지 않게
        msg = f"{type(e).__name__}: {e}"[:200]
        return {"ok": False, "hidden": f"0/{hidden_total}", "regress_ok": False, "regress": "NA (grade_error)",
                "tools_ms": 0.0, "log": "채점기 오류로 결과 없음", "log_full": msg, "grade_error": msg}


def error_type(applied: int, errs: list[str], gr: dict | None) -> str:
    if any("편집 블록 없음" in e for e in errs):
        return "no_edit"
    if errs and not applied:
        return "apply_fail"
    if gr is None:
        return "apply_fail"
    if gr.get("grade_error"):   # 11-26 T-029 후속: 채점기 예외. 다시 잴 대상(실패로 세지 않는다)
        return "grade_error"
    if gr["ok"]:
        return "pass" if not errs else "pass_partial_apply"
    if gr.get("mutants"):   # 11-23 Y3: 쓴 테스트의 기대값이 틀려 원본에서 실패하면 test_fail (y9 원장 5행은 import_or_syntax 로 찍힘)
        return "import_or_syntax" if gr["collect_error"] else ("regress_fail" if not gr["regress_ok"] else "test_fail")
    if "error" in gr.get("log_full", gr["log"]).lower() and gr["hidden"].startswith("0/"):
        return "import_or_syntax"
    return "regress_fail" if not gr["regress_ok"] and gr["hidden"].split("/")[0] == gr["hidden"].split("/")[1] else "test_fail"


# ── 입력 만들기 (preload) ───────────────────────────────────────────────────
def file_block(root: Path, rel: str, limit: int | None = None) -> str:
    body = (root / rel).read_text(encoding="utf-8")
    if limit is not None and len(body) > limit:
        cut = body.rfind("\n", 0, limit)
        body = body[: max(cut, 0)] + "\n# ... (이 파일의 뒷부분 생략)\n"
    return f"### FILE: {rel}\n```python\n{body}\n```\n\n"


def build_preload(root: Path, task_cfg: dict, pad_chars: int) -> str:
    head = "다음은 작업 중인 저장소(pypa/packaging)의 파일들이다. 맨 아래의 과제를 수행하라.\n\n"
    pad, n = [], 0
    for rel in PAD_POOL:
        if n >= pad_chars:
            break
        blk = file_block(root, rel, limit=pad_chars - n)
        pad.append(blk)
        n += len(blk)
    req = "".join(file_block(root, rel) for rel in task_cfg["required_files"])
    task = (TASKS / task_cfg["task"] / "prompt.md").read_text(encoding="utf-8")
    return head + "".join(pad) + req + "### 과제\n" + task + "\n" + FORMAT


# ── 대상 미리 넣기 (12-02, docs/ontology-index-20261202.md) ─────────────────────
# 워커의 티켓 첫 줄 '대상: 파일 · 함수()' 를 X3 에 옮긴 것. 지휘자가 아는 정보만 쓴다:
# 파일 = 과제의 필수 파일(지휘자가 files 로 주는 것), 함수 = 지시문에 이름이 나오는 그 파일의 함수 · 메서드.
# 숨은 테스트 · 정답 패치는 보지 않는다. 클래스 전체는 넣지 않는다(크다).
PRELOAD_MAX_TOKENS = 6000


def preload_targets(root: Path, required: list[str], task_txt: str, max_tokens: int) -> tuple[str, list[str], int]:
    """(블록 텍스트, 넣은 심볼 id, 추정 토큰). 찾은 게 없으면 ('', [], 0)."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "worker"))
    import symbol_index as si
    # 코드로 적힌 이름만(`…` 안 · name( 꼴). 지시문의 보통 낱말(release · dev 등)이 같은 이름의 속성을 끌어오지 않게 (12-02 사전 점검)
    words = set(re.findall(r"([A-Za-z_][A-Za-z0-9_]{2,})\s*\(", task_txt))
    for m in re.findall(r"`([^`]+)`", task_txt):
        words |= set(re.findall(r"[A-Za-z_][A-Za-z0-9_]{2,}", m))
    parts, ids, used = [], [], 0
    for rel in required:
        p = root / rel
        if not rel.endswith(".py") or not p.is_file():
            continue
        src = p.read_text(encoding="utf-8", errors="replace")
        for n in si.index_source(rel, src)[0]:
            if n["kind"] not in ("function", "method") or n["name"] not in words or n["name"].startswith("__"):
                continue
            tok = si.span_tokens(src, [(n["start"], n["end"])])
            if used + tok > max_tokens:
                continue
            used += tok
            ids.append(n["id"])
            parts.append(f"{rel} {n['start']}-{n['end']}줄 ({n['qual']}):\n```python\n{si.numbered(src, n['start'], n['end'])}\n```")
    if not parts:
        return "", [], 0
    return ("### 대상 코드 (지시문에 나온 함수, 현재 저장소 기준 · 줄 번호 포함)\n" + "\n\n".join(parts) +
            "\n이 범위는 다시 읽지 않아도 된다. 다른 부분이 필요하면 read_file 로 본다."), ids, used


def count_tokens(base_url: str, api_key: str, prompt: str, timeout: float) -> int | None:
    return (rb.stream_chat(base_url, api_key, prompt, 1, timeout).get("usage") or {}).get("prompt_tokens")


# ── 도구 탐색 (navigate) ────────────────────────────────────────────────────
TOOLS = [
    {"type": "function", "function": {"name": "list_files", "description": "저장소 안 파일 목록 (glob 패턴, 최대 200개)",
     "parameters": {"type": "object", "properties": {"pattern": {"type": "string", "description": "예: src/packaging/*.py"}}, "required": ["pattern"]}}},
    {"type": "function", "function": {"name": "grep", "description": "정규식으로 파일 내용 검색 (최대 60줄)",
     "parameters": {"type": "object", "properties": {"pattern": {"type": "string"}, "path_glob": {"type": "string", "description": "예: src/**/*.py"}}, "required": ["pattern"]}}},
    {"type": "function", "function": {"name": "read_file", "description": "파일을 줄 번호와 함께 읽기 (한 번에 최대 400줄)",
     "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "start_line": {"type": "integer"}, "end_line": {"type": "integer"}}, "required": ["path"]}}},
]


# 2026-11-18 T-011: 읽기만 도구 · 쓰기는 텍스트 블록이던 혼합 방식에서 모델이 없는 'SEARCH' 도구를 텍스트로 불렀다.
# 실제 코딩 클라이언트처럼 쓰기도 도구로 한다(C안 = 편집 도구 + 가짜 호출 감지 후 1회 재요청). 마지막 답의 편집 블록도 계속 받는다.
EDIT_TOOL = {"type": "function", "function": {"name": "edit_file",
             "description": "파일 수정: old_string(현재 내용과 공백까지 정확히 같고 파일 안에서 한 번만 나오는 부분)을 new_string 으로 바꾼다. "
                            "old_string 을 빈 문자열로 주면 새 파일을 만든다. read_file 출력의 줄 번호는 old_string 에 넣지 않는다.",
             "parameters": {"type": "object", "properties": {"path": {"type": "string", "description": "저장소 루트 기준 경로"},
                            "old_string": {"type": "string"}, "new_string": {"type": "string"}},
                            "required": ["path", "old_string", "new_string"]}}}
NAV_TOOLS = TOOLS + [EDIT_TOOL]
NAV_FORMAT = ("수정은 edit_file 도구로 직접 하라(필요하면 여러 번). 사용할 수 있는 도구는 list_files · grep · read_file · edit_file 뿐이다. "
              "기존 테스트 파일은 고치지 마라. 수정을 마쳤으면 도구 없이 무엇을 바꿨는지 짧게 답하고 끝내라.")
FAKE_CALL_RE = re.compile(r"<tool_call>|<function=")


EDIT_HINT = False           # H6 (--edit-hint on): old_string 0회 일치면 가장 비슷한 원문 구간을 공백 그대로 돌려준다
EDIT_HINT_LINES = 12


def _closest_region(text: str, old: str) -> str:
    """old_string 과 가장 비슷한 연속 구간(같은 줄 수, 최대 EDIT_HINT_LINES)을 원문 그대로. 비슷한 게 없으면 빈 문자열."""
    import difflib
    src = text.splitlines()
    want = [ln for ln in old.splitlines()]
    while want and not want[0].strip():
        want.pop(0)
    if not src or not want:
        return ""
    n = min(len(want), EDIT_HINT_LINES)
    key = want[0].strip()
    best, best_i = 0.0, -1
    for i, ln in enumerate(src):
        s = ln.strip()
        if not s:
            continue
        r = difflib.SequenceMatcher(None, key, s).ratio()
        if r > best:
            best, best_i = r, i
    if best < 0.6:
        return ""
    if n > 1:   # 첫 줄이 같은 후보가 여럿이면 구간 전체로 다시 고른다
        cands = [i for i, ln in enumerate(src) if ln.strip() and difflib.SequenceMatcher(None, key, ln.strip()).ratio() >= best - 1e-9]
        joined = "\n".join(want[:n])
        best_i = max(cands, key=lambda i: difflib.SequenceMatcher(None, joined, "\n".join(src[i:i + n])).ratio())
    return "\n".join(src[best_i:best_i + n])


SYNTAX_CHECK = False        # T1 (--syntax-check on, 11-22): .py 편집 결과가 파싱되지 않으면 쓰지 않고 줄 번호 · 주변을 알려 준다
SYNTAX_CONTEXT = 3
SYNTAX_REJECTS = [0]        # 실행마다 navigate_loop 가 0 으로 되돌림
H8 = False                  # H8 (--h8 on, 11-23): 편집 검사 · 남은 턴 알림 · 끝 검사 + 요구사항 체크 턴(예산 밖 도구 턴 최대 2). T1 포함


def syntax_problem(path: str, text: str) -> str | None:
    """T1: .py 이고 파싱이 안 되면 모델에게 줄 설명(줄 번호 · 메시지 · 편집 후 주변 줄). 아니면 None."""
    if not SYNTAX_CHECK or not path.endswith(".py"):
        return None
    try:
        ast.parse(text, filename=path)
        return None
    except SyntaxError as ex:
        n = ex.lineno or 1
        lines = text.splitlines()
        s, e = max(1, n - SYNTAX_CONTEXT), min(len(lines), n + SYNTAX_CONTEXT)
        ctx = "\n".join(f"{i:5d}{'>' if i == n else ' '} {lines[i - 1]}" for i in range(s, e + 1))
        return (f"오류: 이 편집을 적용하면 {path} 에 문법 오류가 생겨 적용하지 않았다(파일은 그대로다). "
                f"줄 {n}: {ex.msg}\n편집을 적용했을 때 그 부근(> 가 오류 줄):\n```\n{ctx}\n```\n"
                "들여쓰기 · 괄호 · 콜론을 확인해 old_string · new_string 을 고쳐 다시 호출하라.")


def _write_checked(p: Path, path: str, new_text: str) -> str | None:
    """T1 검사를 통과하면 쓰고 None, 아니면 쓰지 않고 오류 메시지."""
    bad = syntax_problem(path, new_text)
    if bad:
        SYNTAX_REJECTS[0] += 1
        return bad
    p.write_text(new_text, encoding="utf-8", newline="\n")
    return None


def edit_file(root: Path, args: dict, deny: tuple[str, ...]) -> tuple[bool, str]:
    path = args.get("path") or ""
    old, new = args.get("old_string"), args.get("new_string")
    if old is None or new is None:
        return False, "오류: path · old_string · new_string 이 모두 필요하다"
    p = (root / path).resolve()
    if not path or root.resolve() not in p.parents or ".git" in p.parts or (path not in WRITE_ALLOW and any(d in Path(path).parts for d in deny)) or (deny and protected_path(path)):
        return False, f"오류: 수정할 수 없는 경로 {path} (테스트 파일 · 저장소 밖 금지)"
    if old == "":
        if p.exists() and not (H10 and path in CREATED_FILES):
            return False, f"오류: {path} 는 이미 있다. 바꿀 부분을 old_string 으로 줘라"
        if (bad := syntax_problem(path, new)):
            SYNTAX_REJECTS[0] += 1
            return False, bad
        rewrote = p.exists()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(new, encoding="utf-8", newline="\n")
        CREATED_FILES.add(path)
        if rewrote:   # H10 c
            return True, f"{path} 를 통째로 다시 썼다 ({len(new.splitlines())}줄)"
        return True, f"새 파일 {path} 를 만들었다 ({len(new.splitlines())}줄)"
    if not p.is_file():
        return False, f"오류: {path} 파일이 없다"
    text = p.read_text(encoding="utf-8")
    LAST_EDIT_HOW[0] = "exact"
    if EDIT_APPLY == "lenient":
        nt, how, lines = lenient_replace(text, old, new)
        LAST_EDIT_HOW[0] = how
        if H10 and nt is not None and how != "exact" and _py_breaks(path, text, nt):   # H10 b
            LAST_EDIT_HOW[0] = how + "_syntax_reject"
            return False, (f"오류: old_string 을 들여쓰기 · 공백을 맞춰 찾았지만({how}) 그대로 바꾸면 {path} 의 문법이 깨진다. "
                           "read_file 로 원문을 다시 보고 old_string · new_string 의 들여쓰기를 정확히 맞춰라")
        if nt is not None:
            if (bad := _write_checked(p, path, nt)):
                return False, bad
            note = {"exact": "", "rstrip": " (줄 끝 공백 차이는 무시하고 맞췄다)", "strip": " (줄마다 앞뒤 공백 차이는 무시하고 파일 들여쓰기에 맞춰 적용했다)"}.get(
                how, f" (old_string 전체를 {how[6:]}칸 옮겨야 맞았다 - 들여쓰기를 맞춰 적용했다)")
            return True, f"{path} 를 고쳤다 (-{len(old.splitlines())}줄 +{len(new.splitlines())}줄){note}"
        if how == "multi":
            return False, (f"오류: old_string 이 {path} 의 여러 곳(줄 {', '.join(map(str, lines))})에서 일치한다. "
                           "고칠 곳의 앞뒤 줄을 더 넣어 한 곳만 맞게 하라")
    n = text.count(old)
    if n != 1:
        hint ="read_file 로 현재 내용을 다시 확인하고 공백 · 들여쓰기까지 그대로 복사하라" if n == 0 else "앞뒤 줄을 더 넣어 한 곳만 맞게 하라"
        msg = f"오류: old_string 이 {path} 에서 {n}회 일치한다 (정확히 1회여야 함). {hint}"
        if n == 0 and EDIT_HINT:
            near = _closest_region(text, old)
            if near:
                msg += f"\n가장 비슷한 현재 원문(공백 그대로, 줄 번호 없음 - old_string 은 이것을 그대로 복사해 만들어라):\n```\n{near}\n```"
        return False, msg
    if (bad := _write_checked(p, path, text.replace(old, new, 1))):
        return False, bad
    return True, f"{path} 를 고쳤다 (-{len(old.splitlines())}줄 +{len(new.splitlines())}줄)"


# T2 (--code-tools on, 11-22): 큰 파일을 처음부터 넘겨 읽는 대신 구조를 보고 필요한 정의만 읽는 도구.
# metadata · specifier 실패 실행은 read_file 로 12,000자씩 4~6번 넘겨 읽느라 호출 상한 · 문맥을 썼다(l2 문서 1절, effort 문서).
OUTLINE_MAX = 300
SYMBOL_MAX_LINES = 400
CODE_TOOLS = [
    {"type": "function", "function": {"name": "outline",
     "description": "파이썬 파일의 구조: 클래스 · 함수 · 메서드 이름과 줄 범위(시작-끝), 함수 인자. 큰 파일은 먼저 이것으로 위치를 찾아라",
     "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}},
    {"type": "function", "function": {"name": "read_symbol",
     "description": "파이썬 파일에서 정의 하나의 전체 소스를 줄 번호와 함께 읽기. name 은 함수 · 클래스 이름이거나 '클래스.메서드' (최대 400줄)",
     "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "name": {"type": "string", "description": "예: Metadata.from_raw 또는 _parse_marker"}},
                    "required": ["path", "name"]}}},
]
CODE_TOOL_NAMES = {"outline", "read_symbol"}
CODE_TOOLS_NOTE = ("outline · read_symbol 도구도 쓸 수 있다. 큰 파이썬 파일은 처음부터 넘겨 읽지 말고 outline 으로 구조를 본 뒤 "
                   "read_symbol 이나 read_file(start_line · end_line)로 필요한 부분만 읽어라.")


def _defs(tree: ast.AST):
    """(점 이름, 노드, 깊이) - 모듈 최상위와 클래스 안(중첩 클래스 포함)만. 함수 안의 함수는 뺀다."""
    def walk(body, prefix, depth):
        for n in body:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                name = f"{prefix}{n.name}"
                yield name, n, depth
                if isinstance(n, ast.ClassDef):
                    yield from walk(n.body, name + ".", depth + 1)
    yield from walk(tree.body, "", 0)


def _start(n) -> int:
    return min([n.lineno] + [d.lineno for d in getattr(n, "decorator_list", [])])


def _code_file(root: Path, args: dict) -> tuple[Path | None, str]:
    path = args.get("path") or ""
    p = (root / path).resolve()
    if not path or root.resolve() not in p.parents or ".git" in p.parts or not p.is_file():
        return None, "오류: 읽을 수 없는 경로"
    if not path.endswith(".py"):
        return None, "오류: 파이썬 파일(.py)만 된다. read_file 을 써라"
    return p, path


def code_tool(root: Path, name: str, args: dict) -> str:
    try:
        p, path = _code_file(root, args)
        if p is None:
            return path
        text = p.read_text(encoding="utf-8", errors="replace")
        try:
            tree = ast.parse(text, filename=path)
        except SyntaxError as ex:
            return f"오류: {path} 를 파싱할 수 없다(줄 {ex.lineno}: {ex.msg}). read_file 을 써라"
        defs = list(_defs(tree))
        nlines = len(text.splitlines())
        if name == "outline":
            out = [f"{path} ({nlines}줄)"]
            for qual, n, depth in defs[:OUTLINE_MAX]:
                kind = "class" if isinstance(n, ast.ClassDef) else "def"
                sig = ""
                if kind == "def":
                    a = n.args
                    names = [x.arg for x in a.posonlyargs + a.args] + ([f"*{a.vararg.arg}"] if a.vararg else []) \
                        + [x.arg for x in a.kwonlyargs] + ([f"**{a.kwarg.arg}"] if a.kwarg else [])
                    sig = f"({', '.join(names)})"
                out.append(f"{'  ' * depth}{_start(n)}-{n.end_lineno}  {kind} {qual.rsplit('.', 1)[-1]}{sig}")
            if len(defs) > OUTLINE_MAX:
                out.append(f"... ({len(defs)}개 중 {OUTLINE_MAX}개)")
            return "\n".join(out)
        if name == "read_symbol":
            want = (args.get("name") or "").strip()
            hits = [(q, n) for q, n, _ in defs if q == want] or [(q, n) for q, n, _ in defs if q.rsplit(".", 1)[-1] == want]
            if not hits:
                import difflib
                near = difflib.get_close_matches(want, [q for q, _, _ in defs], n=5, cutoff=0.5)
                return f"오류: {path} 에 {want!r} 정의가 없다." + (f" 비슷한 이름: {', '.join(near)}" if near else " outline 으로 이름을 확인하라")
            if len(hits) > 1:
                return f"오류: {want!r} 가 여러 곳에 있다: " + ", ".join(f"{q} (줄 {_start(n)})" for q, n in hits) + ". '클래스.메서드' 로 골라라"
            q, n = hits[0]
            lines = text.splitlines()
            s, e = _start(n), n.end_lineno
            cut = e - s + 1 > SYMBOL_MAX_LINES
            e2 = s + SYMBOL_MAX_LINES - 1 if cut else e
            body = "\n".join(f"{i:5d}  {lines[i - 1]}" for i in range(s, e2 + 1))
            return f"{path} {q} (줄 {s}-{e})\n{body}" + (f"\n... ({e - s + 1}줄 중 {SYMBOL_MAX_LINES}줄. 나머지는 read_file start_line={e2 + 1})" if cut else "")
        return f"오류: 알 수 없는 도구 {name}"
    except Exception as ex:  # noqa: BLE001
        return f"오류: {ex}"


TOOL_OUT_LIMIT = 12000      # 기준선(H0): 글자 수로 끝을 자른다. 잘린 글자 수는 도구 로그에 남긴다.
FORCE_EDIT_TURNS = 3        # H4: 강제 턴에서 edit_file 만으로 더 고칠 수 있는 횟수

# Q15 (11-19): 공개(기존) 테스트를 도는 도구. --run-tests on 일 때만 준다(H0 는 없음). 숨은 테스트는 채점 때만 tests/ 에
# 잠시 복사되므로(grade) 탐색 중에는 작업 복사본에 없다. 출력은 종료 코드 · 요약 · 첫 실패 · 재현 명령만, 전체 로그는 하네스 쪽 파일.
RUN_TESTS_TIMEOUT = 120
RUN_TESTS_TOOL = {"type": "function", "function": {"name": "run_tests",
                  "description": "기존(공개) 테스트를 돌린다. 인자 없이 부르면 이 과제와 관련된 기존 테스트 전체, path 로 tests/ 아래 "
                                 "파일 하나만. 결과: 종료 코드 · 통과/실패 수 · 첫 실패 · 재현 명령 (최대 120초)",
                  "parameters": {"type": "object", "properties": {"path": {"type": "string", "description": "예: tests/test_utils.py (선택)"}}}}}
RUN_TESTS_NOTE = "run_tests 도구로 기존(공개) 테스트를 돌려 결과를 볼 수 있다. 새 기능을 채점하는 테스트는 비공개라 여기에 없다."
# H13a (12-08): --run-tests tests-only 면 테스트 작성 과제(grade=mutants)에만 run_tests 를 준다. 다른 과제는 도구 목록 · 안내문 ·
# config 가 off 와 같다. 테스트 작성 과제에선 인자 없이 부르면 쓸 테스트 파일(있으면)과 회귀 테스트를 함께 돈다.
RUN_TESTS_NOTE_T = ("run_tests 도구로 테스트를 돌려 결과를 볼 수 있다. 인자 없이 부르면 네가 쓰는 테스트 파일(만들었으면)과 기존 테스트를, "
                    "path 로 파일 하나만 돈다. 쓴 테스트는 지금(원본) 코드에서 모두 통과해야 한다.")
# H13b (12-08): 테스트 작성 과제에서 모델이 일찍 끝내려 하면 하네스가 쓴 테스트 파일을 원본에서 한 번 돌려,
# 없거나 실패면 결과를 주고 도구 턴을 최대 H13B_EXTRA 번 더 준다(한 실행에 한 번).
H13B_EXTRA = 4


# 12-08 H15(docs/h15-plan-20261208.md): 학습으로 만든 지침(플레이북)을 과제 본문 뒤에 넣는다. 기본 꺼짐 = 기존과 출력 동일.
PLAYBOOK_MAX_CHARS = 4500   # 약 1,500 토큰(CHARS_PER_TOKEN 3.0). 64K 맥락 보호
PLAYBOOK_HEAD = "### 작업 지침 (이전 과제들에서 정리한 일반 지침. 이 과제와 맞지 않는 항목은 무시해도 된다)\n"
EVAL_SET_KEYS = ("x3", "y", "t")   # 최종 판정용 세트. 플레이북이 이 과제들을 가리키면 안 된다


def eval_leak_terms() -> set[str]:
    """평가 세트(X3 · Y · T)를 가리키는 이름: 과제 이름 · 숨은 테스트 함수 이름 · 테스트 파일 이름 · 지시문의 `밑줄_이름`."""
    terms: set[str] = set()
    for key in EVAL_SET_KEYS:
        for d in sorted(q for q in Path(TASK_SETS[key]).iterdir() if (q / "task.json").exists()):
            terms.add(d.name)
            tc = json.loads((d / "task.json").read_text(encoding="utf-8"))
            if tc.get("test_file"):
                terms.add(Path(tc["test_file"]).name)
            h = d / "private" / "test_x3_hidden.py"
            if h.exists():
                terms.update(re.findall(r"^def (test_\w+)", h.read_text(encoding="utf-8"), flags=re.M))
            pm = d / "prompt.md"
            if pm.exists():
                terms.update(w for w in re.findall(r"`([A-Za-z_][\w.]*_[\w.]*)`", pm.read_text(encoding="utf-8"))
                             if len(w) >= 6 and not w.startswith("__"))
    return terms


def playbook_leaks(text: str, terms: set[str]) -> list[str]:
    return sorted(t for t in terms if re.search(r"(?<![\w.])" + re.escape(t) + r"(?!\w)", text))


def load_playbook(path: Path, terms: set[str] | None = None) -> dict:
    """읽고 길이 · 누출을 검사한다. 어기면 실행을 멈춘다(SystemExit)."""
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        raise SystemExit(f"플레이북이 비었다: {path}")
    if len(text) > PLAYBOOK_MAX_CHARS:
        raise SystemExit(f"플레이북이 {len(text)}자 > 상한 {PLAYBOOK_MAX_CHARS}자: {path}")
    hits = playbook_leaks(text, eval_leak_terms() if terms is None else terms)
    if hits:
        raise SystemExit(f"플레이북이 평가 세트 이름을 담고 있다(누출): {', '.join(hits[:10])}")
    return {"text": text, "sha256": rb.sha256_bytes(text.encode("utf-8")), "chars": len(text)}


def playbook_block(pb: dict | None) -> str:
    return (PLAYBOOK_HEAD + pb["text"] + "\n\n") if pb else ""


def run_tests_mode(mode: str, task_cfg: dict) -> bool:
    """H13a: 이 과제에 run_tests 를 줄지. on = 모든 과제, tests-only = 테스트 작성 과제(grade=mutants)만."""
    return mode == "on" or (mode == "tests-only" and task_cfg.get("grade") == "mutants")


def _first_failure(out: str) -> str:
    lines = out.splitlines()
    head = re.compile(r"_{3,} .+ _{3,}$")
    start = next((i for i, ln in enumerate(lines) if head.match(ln.strip())), None)
    if start is None:
        hit = [ln for ln in lines if ln.startswith(("FAILED", "ERROR", "E "))]
        return ("\n".join(hit[:15]) or "\n".join(lines[-15:]))[:1500]
    end = next((j for j in range(start + 1, len(lines)) if head.match(lines[j].strip()) or re.match(r"={3,}.*={3,}$", lines[j].strip())),
               len(lines))
    block = lines[start:end]
    if len("\n".join(block)) <= 1500:
        return "\n".join(block)
    # 길면 제목 줄 + 끝부분(실제 오류 줄 · E 줄은 블록 끝에 있다; 앞쪽은 pytest 내부 호출 경로)
    tail: list[str] = []
    for ln in reversed(block[1:]):
        if len("\n".join([block[0], "...", ln, *tail])) > 1500:
            break
        tail.insert(0, ln)
    return "\n".join([block[0], "...", *tail])


def make_run_tests(default_files: list[str], own_file: str | None = None, test_dirs: tuple[str, ...] = ("tests",),
                   pythonpath=None):
    """작업 복사본(root)에서 공개 테스트를 도는 함수. (ok, 모델에 줄 문자열). ok=False 는 잘못된 경로 · 시간 초과 · 돌릴 파일 없음.
    own_file(H13a): 테스트 작성 과제에서 모델이 쓸 파일 — 인자 없이 부를 때 그 파일이 있으면 맨 앞에 넣는다.
    test_dirs · pythonpath(root -> 문자열): 워커용. 기본값은 측정(run_x3)과 같다(tests/ · root/src)."""

    def run_tests(root: Path, args: dict) -> tuple[bool, str]:
        path = str((args or {}).get("path") or "").strip()
        if path:
            target = (root / path).resolve()
            in_tests = any((root / d).resolve() in target.parents for d in test_dirs)
            if not in_tests or target.suffix != ".py" or not target.is_file() or "x3_hidden" in target.name:
                return False, f"오류: {'/ · '.join(test_dirs)}/ 아래에 있는 테스트 파일만 돌릴 수 있다 ({path})"
            files = [target.relative_to(root.resolve()).as_posix()]
        else:
            files = ([own_file] if own_file and (root / own_file).is_file() else []) + list(default_files)
            if not files:
                return False, "오류: 돌릴 테스트 파일이 아직 없다. 테스트 파일을 먼저 만들거나 path 로 파일 하나를 지정하라"
        cmd = [PYX, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=", "--tb=short", *files]
        env = {**os.environ, "PYTHONPATH": pythonpath(root) if pythonpath else str(root / "src"), "PYTHONDONTWRITEBYTECODE": "1"}
        try:
            r = subprocess.run(cmd, cwd=root, capture_output=True, text=True, errors="replace", timeout=RUN_TESTS_TIMEOUT, env=env)
        except subprocess.TimeoutExpired:
            return False, f"오류: 테스트가 {RUN_TESTS_TIMEOUT}초 안에 끝나지 않았다. path 로 파일 하나만 돌려라"
        out = (r.stdout or "") + (r.stderr or "")
        logdir = root.parent / f"{root.name}_testlogs"
        logdir.mkdir(exist_ok=True)
        n = len(list(logdir.glob("run*.log"))) + 1
        (logdir / f"run{n}.log").write_text(out, encoding="utf-8")
        summary = next((ln.strip("= ") for ln in reversed(out.splitlines()) if re.search(r"\d+ (passed|failed|errors?)\b", ln)),
                       "(요약 줄 없음)")
        repro = "PYTHONPATH=src python -m pytest -q --tb=short " + " ".join(files)
        text = f"종료 코드 {r.returncode}\n요약: {summary}\n"
        if r.returncode:
            text += "첫 실패:\n" + _first_failure(out) + "\n"
        return True, text + f"재현: {repro}\n(전체 로그 {len(out.splitlines())}줄은 하네스 쪽에 저장됨)"

    return run_tests


def to_anthropic(msgs: list, tools: list | None) -> dict:
    """Chat Completions 메시지 -> Anthropic Messages 요청 (서버 count_tokens 로 '보낼 요청 전체' 를 세기 위해)."""
    system, out = [], []
    for m in msgs:
        role = m["role"]
        if role == "system":
            system.append(m.get("content") or "")
        elif role == "tool":
            blk = {"type": "tool_result", "tool_use_id": m.get("tool_call_id", ""), "content": m.get("content") or ""}
            if out and out[-1]["role"] == "user" and isinstance(out[-1]["content"], list) and \
                    all(b.get("type") == "tool_result" for b in out[-1]["content"]):
                out[-1]["content"].append(blk)
            else:
                out.append({"role": "user", "content": [blk]})
        elif role == "assistant" and (m.get("tool_calls") or m.get("reasoning_content")):
            # H2: reasoning_content 는 thinking 블록으로 센다 (서버 count_tokens 가 렌더링함을 11-18 확인: +482 토큰 / 482 기대)
            blocks = [{"type": "thinking", "thinking": m["reasoning_content"], "signature": ""}] if m.get("reasoning_content") else []
            blocks += [{"type": "text", "text": m["content"]}] if m.get("content") else []
            for c in m.get("tool_calls") or []:
                try:
                    inp = json.loads(c["function"].get("arguments") or "{}")
                except json.JSONDecodeError:
                    inp = {}
                blocks.append({"type": "tool_use", "id": c.get("id", ""), "name": c["function"]["name"], "input": inp})
            out.append({"role": "assistant", "content": blocks})
        else:
            out.append({"role": role, "content": m.get("content") or ""})
    req = {"model": "strata", "messages": out, "max_tokens": 1}
    if system:
        req["system"] = "\n\n".join(system)
    if tools:
        req["tools"] = [{"name": t["function"]["name"], "description": t["function"].get("description", ""),
                         "input_schema": t["function"]["parameters"]} for t in tools]
    return req


def count_exact(base_url: str, api_key: str, msgs: list, tools: list | None, timeout: float = 60) -> int | None:
    """서버 토크나이저 · 템플릿으로 센 입력 토큰 (/v1/messages/count_tokens, 모델은 돌지 않음). 실패하면 None."""
    try:
        req = urllib.request.Request(base_url.rstrip("/") + "/v1/messages/count_tokens", data=rb.canon(to_anthropic(msgs, tools)),
                                     method="POST", headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}",
                                                             "x-api-key": api_key, "anthropic-version": "2023-06-01"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return int(json.loads(r.read().decode("utf-8"))["input_tokens"])
    except Exception:  # noqa: BLE001
        return None


def _tool_ok(fn: str, out: str) -> bool:
    return not out.startswith("오류")


def _reread_key(root: Path, args: dict):
    """C1: (경로, 시작 줄, 끝 줄, 파일 해시). 파일이 없거나 저장소 밖이면 None."""
    import hashlib
    path = str(args.get("path") or "")
    target = (root / path).resolve()
    if not path or root.resolve() not in target.parents or not target.is_file():
        return None
    digest = hashlib.sha1(target.read_bytes()).hexdigest()
    return (path, int(args.get("start_line") or 1), str(args.get("end_line") or ""), digest)


# L2 (11-21, 25-4, docs/l2-mask-20261121.md): 관찰 마스킹. 입력이 MASK_AT 를 넘으면 그때 한 번에, 최근 MASK_KEEP 개를 뺀
# 오래된 큰 도구 결과를 자리표시로 바꾼다(입력이 MASK_TO 아래가 될 때까지만). 매 턴 지우지 않아 재처리는 마스킹 1번에 1회.
MASK_AT, MASK_TO, MASK_KEEP, MASK_MIN_CHARS = 16000, 10000, 2, 400


def _mask_desc(fn: str, args) -> str:
    if not isinstance(args, dict):
        return fn
    if fn == "read_file":
        s, e = args.get("start_line"), args.get("end_line")
        rng = f" 줄 {s or 1}~{e or '끝'}" if (s or e) else " 처음부터"
        return f"read_file {args.get('path', '')}{rng}"
    if fn == "grep":
        return f"grep {args.get('pattern', '')!r}" + (f" ({args['path']})" if args.get("path") else "")
    if fn == "list_files":
        return f"list_files {args.get('path', '') or '.'}"
    return fn


def edit_log_args(args: dict) -> dict:
    """tools_r*.json 에 남길 edit_file 인자. 12-06: new_string 이 없어 y9t Y3 를 다시 채점하지 못했다
    (docs/grader-integrity-20261206.md). 이제 old_string · new_string 원문을 모두 남겨 편집을 그대로 재생할 수 있다.
    모델에게 가는 내용은 바뀌지 않는다(edit_file 결과는 마스킹 대상도 아니다)."""
    old, new = args.get("old_string"), args.get("new_string")
    return {"path": args.get("path"), "old_chars": len(old or ""), "new_chars": len(new or ""),
            "old_string": old, "new_string": new}


def replay_edits(root: Path, tool_log: list, deny: tuple[str, ...] = TEST_DIRS) -> tuple[int, int]:
    """tools_r*.json 의 성공한 edit_file 을 순서대로 새 사본에 다시 적용한다(사후 재채점용). (적용 수, 원문 없어 건너뛴 수)."""
    done = skipped = 0
    for t in tool_log:
        if t.get("tool") != "edit_file" or not t.get("ok"):
            continue
        a = t.get("args") or {}
        if a.get("new_string") is None or a.get("old_string") is None:
            skipped += 1
            continue
        ok, _ = edit_file(root, {"path": a.get("path"), "old_string": a["old_string"], "new_string": a["new_string"]}, deny)
        done += ok
    return done, skipped


def mask_old_outputs(msgs: list, tool_meta: list, in_now: int, masked: set, mask_to: int = None, keep: int = None,
                     min_chars: int = None, cpt: float = None) -> tuple[int, int]:
    """tool_meta = [(msgs 위치, 도구 이름, 인자)] (도구 결과 순서), masked = 이미 지운 위치. 오래된 것부터 지운다. (지운 수, 지운 글자 수)."""
    mask_to = MASK_TO if mask_to is None else mask_to
    keep = MASK_KEEP if keep is None else keep
    min_chars = MASK_MIN_CHARS if min_chars is None else min_chars
    cpt = CHARS_PER_TOKEN if cpt is None else cpt
    n = freed = 0
    est = in_now
    for idx, fn, args in (tool_meta[:-keep] if keep else tool_meta):
        if est <= mask_to:
            break
        m = msgs[idx]
        old = m.get("content") or ""
        if fn == "edit_file" or idx in masked or len(old) < min_chars:
            continue
        ph = f"(문맥 절약: 이 도구 결과({_mask_desc(fn, args)}, {len(old)}자)는 지웠다. 필요하면 다시 호출하라.)"
        m["content"] = ph
        masked.add(idx)
        n += 1
        freed += len(old) - len(ph)
        est -= (len(old) - len(ph)) / cpt
    return n, freed


EFFORT_LEVELS = ("low", "medium", "high", "xhigh")   # 11-22 노력치(STATE 26). 문턱 None = ctx - budget - 2048
EFFORT = {"low": (24320 - 2048, 12), "medium": (24320 - 2048, 20), "high": (None, 20), "xhigh": (None, 30)}


def resolve_effort(a) -> None:
    """--effort 를 force_at · max_steps 로 푼다. 노력치와 직접 값을 같이 주면 거부(어느 쪽인지 원장에서 헷갈리지 않게)."""
    effort = getattr(a, "effort", "none") or "none"
    if effort == "none":
        a.max_steps = 20 if a.max_steps is None else a.max_steps
        a.force_at = a.force_at if a.force_at is not None else (24320 - 2048 if a.ctx == 32768 else a.ctx - a.budget - 2048)
        return
    assert a.force_at is None and a.max_steps is None, "--effort 와 --force-at · --max-steps 는 같이 쓰지 않는다"
    f, s = EFFORT[effort]
    a.force_at = f if f is not None else a.ctx - a.budget - 2048
    a.max_steps = s
    assert a.force_at <= a.ctx - a.budget - 2048, f"문턱 {a.force_at} 이 ctx {a.ctx} 에 비해 크다"


def _h8_text(root: Path, path) -> str | None:
    """H8: 작업 복사본 안 파일의 현재 내용(없거나 밖이면 None)."""
    try:
        p = (root / str(path or "")).resolve()
        if root.resolve() in p.parents and p.is_file():
            return p.read_text(encoding="utf-8")
    except (OSError, ValueError, UnicodeDecodeError):
        pass
    return None


def navigate_loop(root: Path, msgs: list, a, api_key: str, deny: tuple[str, ...], chat=None, counter=None) -> dict:
    """도구 탐색 루프(X3 · SWE 공용). 편집은 edit_file 로 작업 트리에 바로 적용된다.

    v3 (2026-11-18 하네스 점검): (1) 인자 JSON 이 깨지면 {} 로 실행하지 않고 오류를 돌려준다 (bad_json),
    (2) 도구 결과마다 ok 를 남겨 오류 난 read_file 을 '읽음' 으로 세지 않는다, (3) 다음 요청의 입력은 이전 턴
    prompt_tokens 가 아니라 보낼 요청 전체를 서버 count_tokens 로 센다(실패 시 추정, 출처를 남김), (4) 턴마다
    prompt_tokens · cached_tokens · timings(cache_n · prompt_n · prompt_ms) 를 남긴다. 서버가 안 주면 None(NA).
    """
    chat = chat or chat_once
    run_tests_fn = getattr(a, "run_tests_fn", None)   # Q15: 있으면 run_tests 도구를 준다(H0 = 없음)
    reread_guard = getattr(a, "reread_guard", "off") == "on"   # C1: 같은 범위 · 같은 내용 재읽기는 안내만
    seen_reads: dict = {}
    code_tools = getattr(a, "code_tools", "off") == "on"   # T2: outline · read_symbol
    nav_tools = NAV_TOOLS + (CODE_TOOLS if code_tools else []) + ([RUN_TESTS_TOOL] if run_tests_fn is not None else [])
    tool_names = ("list_files · grep · read_file · edit_file" + (" · outline · read_symbol" if code_tools else "")
                  + (" · run_tests" if run_tests_fn is not None else ""))
    SYNTAX_REJECTS[0] = 0
    H11_WARNS[0] = 0
    h8_on = H8   # H8: 체크 턴은 한 번(예산 끝 또는 일찍 끝냈을 때), 그 뒤 도구 턴 최대 H8G.H8_EXTRA
    h8_state, eff_max = "none", a.max_steps
    h13b_file = getattr(a, "h13b_file", None) if run_tests_fn is not None else None   # H13b: 테스트 작성 과제에서만 설정
    r_h13b = {"state": "on" if h13b_file else "off", "step": None, "result": None}
    r_h8 = {"state": "on" if h8_on else "off", "trigger": None, "trigger_step": None, "gate_flags": None, "gate": None,
            "gate_ms": 0, "extra_tool_turns": 0, "edit_warnings": 0, "notice": False}
    counter = counter or (lambda m, t: count_exact(a.base_url, api_key, m, t))
    echo = getattr(a, "reasoning_echo", "none")     # H2 (T-013): none = H0 / all = 모든 assistant 턴 / last = 직전 턴만
    r = {"tool_log": [], "turns": [], "model_ms": 0.0, "tool_ms": 0.0, "out_tok": 0, "last_in": 0, "final": "", "status": "ok",
         "edit_ok": 0, "edit_fail": 0, "fake_calls": 0, "bad_json": 0, "tool_errors": 0, "truncated_chars": 0, "budget_cuts": 0,
         "echo_chars": 0, "tests_runs": 0, "reread_skips": 0, "think_wraps": 0, "reasoning": []}
    r["h8"] = r_h8
    r["h13b"] = r_h13b

    def _h8_check(step_i: int, trigger: str) -> None:
        t_g = time.perf_counter()
        g = H8G.gate(root, getattr(a, "h8_task", ""), PYX, list(getattr(a, "h8_regress", []) or []))
        r_h8.update({"state": "check", "trigger": trigger, "trigger_step": step_i, "gate_flags": g["flags"], "gate": g,
                     "gate_ms": round((time.perf_counter() - t_g) * 1000)})
        r["tool_ms"] += (time.perf_counter() - t_g) * 1000
        msgs.append({"role": "user", "content": H8G.checklist_message(getattr(a, "h8_task", ""), g)})

    def add_assistant(m_out: dict, reasoning: str):
        if echo != "none" and reasoning:
            if echo == "last":
                for old in msgs:
                    if old["role"] == "assistant":
                        old.pop("reasoning_content", None)
            m_out["reasoning_content"] = reasoning
            r["echo_chars"] += len(reasoning)
        msgs.append(m_out)
    mask_on = getattr(a, "mask", "off") == "on"   # L2 (25-4): 관찰 마스킹 (H0 = off)
    tool_meta: list = []    # (msgs 위치, 도구, 인자) — 마스킹 대상 찾기용, 서버로는 보내지 않는다
    masked: set = set()
    r.update({"masks": 0, "masked_outputs": 0, "masked_chars": 0, "mask_log": []})
    fake_retry_left = 1
    force_at = getattr(a, 'force_at', 24320 - 2048)   # 워커: ctx - budget - 2048 (32K 에서 같은 값)
    # H4 (11-18 A/B 의 최다 실패 = 강제 마지막 턴 텍스트 편집 블록 불일치): final_turn=edit 이면 강제 턴에 도구를 다 빼지 않고
    # edit_file 만 남겨 최대 FORCE_EDIT_TURNS 번 더 고칠 수 있게 한다. 마지막 한 번은 도구 없이(텍스트 블록도 계속 받음).
    final_turn = getattr(a, "final_turn", "none")
    forced, forced_steps = False, 0
    r["forced_turns"] = 0
    for step in range(a.max_steps + FORCE_EDIT_TURNS + (H8G.H8_EXTRA + 2 if h8_on else 0) + (H13B_EXTRA + 1 if h13b_file else 0)):
        if step >= eff_max and not forced:
            break
        exact = counter(msgs, [EDIT_TOOL] if forced and final_turn == "edit" else (None if forced else nav_tools))
        in_now, src = (exact, "count_tokens") if exact is not None else (r["last_in"], "prev_prompt_tokens")
        if mask_on and not forced and in_now and in_now > MASK_AT:
            n_m, freed = mask_old_outputs(msgs, tool_meta, in_now, masked)
            if n_m:
                r["masks"] += 1
                r["masked_outputs"] += n_m
                r["masked_chars"] += freed
                before = in_now
                exact = counter(msgs, nav_tools)
                in_now, src = (exact, "count_tokens") if exact is not None else (int(in_now - freed / CHARS_PER_TOKEN), "mask_est")
                r["mask_log"].append({"step": step, "in_before": before, "in_after": in_now, "n": n_m, "chars": freed})
        if not forced and step == eff_max - 1 and h8_on and h8_state == "none" and in_now <= force_at:
            h8_state = "check"   # H8: 예산 끝 - 강제 턴 대신 체크 턴(도구 그대로), 강제 턴은 H8G.H8_EXTRA 턴 뒤
            eff_max = step + 1 + H8G.H8_EXTRA
            _h8_check(step, "budget")
            exact = counter(msgs, nav_tools)
            in_now, src = (exact, "count_tokens") if exact is not None else (in_now, src)
        if not forced and (step == eff_max - 1 or in_now > force_at):
            forced = True
            if final_turn == "edit":
                msgs.append({"role": "user", "content": f"이제 읽기 도구(list_files · grep · read_file)는 쓸 수 없다. 남은 수정이 있으면 edit_file 로 하라"
                             f"(최대 {FORCE_EDIT_TURNS}번). 수정을 마쳤으면 도구 없이 무엇을 바꿨는지 짧게 답하라."})
            else:
                msgs.append({"role": "user", "content": "이제 도구를 더 쓸 수 없다. 남은 수정이 있으면 편집 블록 형식으로, 없으면 바꾼 내용을 짧게 답하라.\n\n" + FORMAT})
        if forced:
            forced_steps += 1
            r["forced_turns"] = forced_steps
            last_forced = final_turn != "edit" or forced_steps > FORCE_EDIT_TURNS or a.ctx - (in_now or 0) - 64 < 1024
            if last_forced and final_turn == "edit":
                msgs.append({"role": "user", "content": "edit_file 도 더 쓸 수 없다. 남은 수정이 있으면 편집 블록 형식으로, 없으면 바꾼 내용을 짧게 답하라.\n\n" + FORMAT})
            tools = None if last_forced else [EDIT_TOOL]
            exact = counter(msgs, tools)
            in_now, src = (exact, "count_tokens") if exact is not None else (in_now, src)
        else:
            tools = nav_tools
        force = forced
        mt = max(1024, min(a.budget, a.ctx - in_now - 64)) if in_now else a.budget
        if mt < a.budget:
            r["budget_cuts"] += 1
        t_w = time.perf_counter()
        try:
            data, ms = chat(a.base_url, api_key, msgs, mt, a.timeout, tools)
        except Exception as ex:  # noqa: BLE001
            r["status"], r["final"] = "fail", f"요청 실패: {ex}"
            r["turns"].append({"step": step, "in_count": exact, "in_src": src, "max_tokens": mt, "tools": bool(tools), "error": str(ex)[:200]})
            break
        r["model_ms"] += ms
        u = data.get("usage") or {}
        tm = data.get("timings") or {}
        r["last_in"] = u.get("prompt_tokens") or r["last_in"]
        r["out_tok"] += u.get("completion_tokens") or 0
        msg = data["choices"][0]["message"]
        calls = msg.get("tool_calls") or []
        content = msg.get("content") or ""
        rsn = msg.get("reasoning_content") or ""
        wrap = THINK_WRAP_MARK in rsn
        r["think_wraps"] += int(wrap)
        call_chars = len(json.dumps([c.get("function") for c in calls], ensure_ascii=False)) if calls else 0
        tot = len(rsn) + len(content) + call_chars
        ct = u.get("completion_tokens")
        think_tok = round(ct * len(rsn) / tot) if ct is not None and tot else (0 if ct is not None else None)
        r["reasoning"].append({"step": step, "chars": len(rsn), "wrap": wrap, "text": rsn})
        r["turns"].append({"step": step, "in_count": exact, "in_src": src, "prompt_tokens": u.get("prompt_tokens"),
                           "cached_tokens": (u.get("prompt_tokens_details") or {}).get("cached_tokens"),
                           "cache_n": tm.get("cache_n"), "prompt_n": tm.get("prompt_n"), "prompt_ms": tm.get("prompt_ms"),
                           "predicted_n": tm.get("predicted_n"), "predicted_ms": tm.get("predicted_ms"),
                           "completion_tokens": u.get("completion_tokens"), "max_tokens": mt, "tools": bool(tools),
                           "finish": data["choices"][0].get("finish_reason"), "n_calls": len(calls),
                           "reasoning_chars": len(rsn), "content_chars": len(content), "call_chars": call_chars,
                           "think_cap": think_cap(mt, getattr(a, "reasoning_budget", 0) or 0), "think_wrap": wrap, "think_tok_est": think_tok,
                           "rejected": data.get("strata_rejected_tool_calls"), "wall_ms": round((time.perf_counter() - t_w) * 1000, 1)})
        if not calls:
            if FAKE_CALL_RE.search(content) and not force:
                r["fake_calls"] += 1
                r["tool_log"].append({"step": step, "tool": "(text_tool_call)", "args": {}, "ok": False, "out_chars": len(content)})
                if fake_retry_left:
                    fake_retry_left -= 1
                    add_assistant({"role": "assistant", "content": content}, msg.get("reasoning_content") or "")
                    msgs.append({"role": "user", "content": "방금 답은 도구 호출이 아니라 텍스트로 처리됐다(없는 도구 이름이거나 형식 오류). "
                                 f"사용할 수 있는 도구는 {tool_names} 뿐이다. 파일 수정은 edit_file 로 하라."})
                    continue
            if h8_on and h8_state == "none" and not force:   # H8: 일찍 끝냈으면 체크 턴 한 번(도구 턴 최대 H8G.H8_EXTRA)
                add_assistant({"role": "assistant", "content": content}, msg.get("reasoning_content") or "")
                h8_state = "check"
                eff_max = step + 2 + H8G.H8_EXTRA
                _h8_check(step, "early")
                continue
            if h13b_file and r_h13b["state"] == "on" and not force:   # H13b: 끝내기 전 쓴 테스트를 원본에서 한 번 확인
                r_h13b.update({"state": "checked", "step": step})
                t_c = time.perf_counter()
                if (root / h13b_file).is_file():
                    _, out = run_tests_fn(root, {"path": h13b_file})
                    m_rc = re.search(r"종료 코드 (\d+)", out)
                    rc = int(m_rc.group(1)) if m_rc else -1
                else:
                    out, rc = f"{h13b_file} 이 없다.", None
                r["tool_ms"] += (time.perf_counter() - t_c) * 1000
                r_h13b["result"] = rc
                if rc != 0:
                    r_h13b["state"] = "retry"
                    add_assistant({"role": "assistant", "content": content}, msg.get("reasoning_content") or "")
                    msgs.append({"role": "user", "content": f"끝내기 전에 하네스가 {h13b_file} 을 지금(원본) 코드에서 돌렸다. 테스트는 원본에서 "
                                 f"모두 통과해야 한다(원본이 맞다). 결과:\n{out}\n테스트를 고쳐라(도구 턴 최대 {H13B_EXTRA}번)."})
                    eff_max = step + 2 + H13B_EXTRA
                    continue
            r["final"] = content
            break
        add_assistant({"role": "assistant", "content": content, "tool_calls": calls}, msg.get("reasoning_content") or "")
        for c in calls:
            fn = c["function"]["name"]
            raw = c["function"].get("arguments") or "{}"
            t0 = time.perf_counter()
            try:
                args = json.loads(raw)
                if not isinstance(args, dict):
                    raise json.JSONDecodeError("not an object", raw, 0)
            except json.JSONDecodeError as ex:
                r["bad_json"] += 1
                out, ok, logged = (f"오류: 도구 인자가 올바른 JSON 객체가 아니다 ({ex.msg}). 같은 도구를 올바른 JSON 인자로 다시 호출하라.",
                                   False, {"raw_head": raw[:200]})
            else:
                if fn in CODE_TOOL_NAMES and code_tools:
                    out = code_tool(root, fn, args)
                    ok, logged = not out.startswith("오류:"), args
                elif fn == "run_tests" and run_tests_fn is not None:
                    ok, out = run_tests_fn(root, args)
                    r["tests_runs"] += 1
                    logged = args
                elif fn == "edit_file":
                    pre_txt = _h8_text(root, args.get("path")) if (h8_on or H11) else None
                    ok, out = edit_file(root, args, deny)
                    if (h8_on or H11) and ok:   # H8 · H11: 이 편집으로 새로 생긴 정의 안 된 이름 · 중복 정의를 경고
                        w = H8G.edit_warning(str(args.get("path") or ""), pre_txt, _h8_text(root, args.get("path")) or "")
                        if w:
                            out += w
                            r_h8["edit_warnings"] += 1
                            H11_WARNS[0] += 1
                    r["edit_ok" if ok else "edit_fail"] += 1
                    logged = edit_log_args(args)
                    if EDIT_APPLY == "lenient":   # H7: 실패 원인을 나중에 볼 수 있게 적용 방법을 남긴다
                        logged["how"] = LAST_EDIT_HOW[0]
                else:
                    rkey = _reread_key(root, args) if reread_guard and fn == "read_file" else None
                    if rkey is not None and rkey in seen_reads:
                        out = (f"(이미 본 내용: 턴 {seen_reads[rkey]} 의 read_file 결과와 같은 범위이고 그 뒤 파일이 바뀌지 않았다. "
                               "앞의 결과를 참고하라. 다른 부분이 필요하면 start_line · end_line 을 바꾸거나 grep 으로 위치를 찾아라.)")
                        ok, logged = True, {**args, "reread_guard": True}
                        r["reread_skips"] += 1
                    else:
                        out = (run_tool_paged if getattr(a, "tool_out", "chars") == "paged" else run_tool)(root, fn, args)
                        ok, logged = _tool_ok(fn, out), args
                        if rkey is not None and ok:
                            seen_reads[rkey] = step
            r["tool_ms"] += (time.perf_counter() - t0) * 1000
            if not ok:
                r["tool_errors"] += 1
            cut = max(0, len(out) - TOOL_OUT_LIMIT)
            r["truncated_chars"] += cut
            r["tool_log"].append({"step": step, "tool": fn, "args": logged, "ok": ok, "out_chars": len(out), "truncated": cut})
            tool_meta.append((len(msgs), fn, logged))
            msgs.append({"role": "tool", "tool_call_id": c.get("id", ""), "content": out[:TOOL_OUT_LIMIT]})
        if h8_on and not forced:
            if h8_state == "check":
                r_h8["extra_tool_turns"] += 1
            elif not r_h8["notice"] and (eff_max - 1) - (step + 1) == H8G.H8_NOTICE_LEFT and msgs and msgs[-1]["role"] == "tool":
                msgs[-1]["content"] += H8G.notice_message(H8G.H8_NOTICE_LEFT)
                r_h8["notice"] = True
    r["syntax_rejects"] = SYNTAX_REJECTS[0]
    r["h11_warns"] = H11_WARNS[0]
    r["code_tool_calls"] = sum(1 for t in r["tool_log"] if t["tool"] in CODE_TOOL_NAMES) if code_tools else 0
    return r


def nav_read_ok(tool_log: list) -> set:
    """실제로 내용을 돌려받은 read_file 경로만 (오류 난 읽기는 탐색 성공으로 세지 않는다)."""
    return {t["args"].get("path") for t in tool_log if t["tool"] == "read_file" and t.get("ok", True) and isinstance(t["args"], dict)}


def nav_summary(nr: dict, wall_ms: float, grade_ms: float) -> str:
    """원장 note 용: 호출 수 · 턴별 최대 입력 · 누적 입력 · 새로 읽은 입력 · 캐시 · 시간."""
    ts = [t for t in nr["turns"] if "prompt_tokens" in t]
    pt = [t["prompt_tokens"] for t in ts if t.get("prompt_tokens") is not None]
    new = [t["prompt_n"] for t in ts if t.get("prompt_n") is not None]
    cached = [t["cached_tokens"] for t in ts if t.get("cached_tokens") is not None]
    cnt = [(t["in_count"], t["prompt_tokens"]) for t in ts if t.get("in_count") is not None and t.get("prompt_tokens") is not None]
    na = lambda v: "NA" if v is None else v  # noqa: E731
    return (f"model_calls {len(nr['turns'])}; max_in {na(max(pt) if pt else None)}; sum_in {na(sum(pt) if pt else None)}; "
            f"sum_new_read {na(sum(new) if new else None)}; sum_cached {na(sum(cached) if cached else None)}; "
            f"count_vs_server_max_diff {na(max(abs(c - p) for c, p in cnt) if cnt else None)}; budget_cuts {nr['budget_cuts']}; "
            f"bad_json {nr['bad_json']}; tool_errors {nr['tool_errors']}; truncated_chars {nr['truncated_chars']}; "
            f"echo_chars {nr.get('echo_chars', 0)}; forced_turns {nr.get('forced_turns', 0)}; "
            f"think_wraps {nr.get('think_wraps', 0)}; think_tok_est {think_est(nr)[0]}; think_turn_max_est {think_est(nr)[1]}; "
            f"wall_ms {wall_ms:.0f}; grade_ms {grade_ms:.0f}"
            + (f"; tests_runs {nr['tests_runs']}" if nr.get("tests_runs") else "")
            + (f"; reread_skips {nr['reread_skips']}" if nr.get("reread_skips") else "")
            + (f"; masks {nr['masks']}; masked_outputs {nr['masked_outputs']}; masked_chars {nr['masked_chars']}" if nr.get("masks") else "")
            + (f"; syntax_rejects {nr['syntax_rejects']}" if SYNTAX_CHECK else "")
            + (f"; h11_warns {nr['h11_warns']}" if H11 else "")
            + (f"; code_tool_calls {nr['code_tool_calls']}" if nr.get("code_tool_calls") else "")
            + (f"; h8 {nr['h8']['state']} trigger {nr['h8']['trigger']} step {nr['h8']['trigger_step']} flags {nr['h8']['gate_flags']} "
               f"extra_tool_turns {nr['h8']['extra_tool_turns']} edit_warnings {nr['h8']['edit_warnings']} notice {int(nr['h8']['notice'])} "
               f"gate_ms {nr['h8']['gate_ms']}" if nr.get("h8") and nr["h8"]["state"] != "off" else ""))


def nav_apply_final(root: Path, r: dict, candidates: list[str], deny: tuple[str, ...]) -> tuple[int, list[str], str]:
    """edit_file 로 적용된 수 + 마지막 답의 편집 블록. (적용 수, 오류, 형식 메모)"""
    applied_b, errs = apply_edits(root, r["final"], candidates, deny=deny)
    note = fmt_note()
    if r["edit_ok"] and errs == ["편집 블록 없음"]:
        errs = []
    if r["edit_ok"]:
        note = "format tool" + (f"+{note}" if applied_b else "")
    return r["edit_ok"] + applied_b, errs, note


def _files(root: Path, pattern: str) -> list[str]:
    out = []
    for p in root.rglob("*"):
        rel = p.relative_to(root).as_posix()
        if p.is_file() and not rel.startswith(".git/") and fnmatch.fnmatch(rel, pattern):
            out.append(rel)
    return sorted(out)


def run_tool(root: Path, name: str, args: dict) -> str:
    try:
        if name == "list_files":
            fs = _files(root, args.get("pattern") or "*")
            return "\n".join(fs[:200]) + (f"\n... ({len(fs)}개 중 200개)" if len(fs) > 200 else "") or "(없음)"
        if name == "grep":
            rx = re.compile(args["pattern"])
            hits = []
            for rel in _files(root, args.get("path_glob") or "src/**/*.py"):
                for i, line in enumerate((root / rel).read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                    if rx.search(line):
                        hits.append(f"{rel}:{i}: {line[:200]}")
                        if len(hits) >= 60:
                            return "\n".join(hits) + "\n... (60줄에서 멈춤)"
            return "\n".join(hits) or "(일치 없음)"
        if name == "read_file":
            p = (root / args["path"]).resolve()
            if root.resolve() not in p.parents or ".git" in p.parts or not p.is_file():
                return "오류: 읽을 수 없는 경로"
            lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
            s = max(1, int(args.get("start_line") or 1))
            e = min(len(lines), int(args.get("end_line") or s + 399), s + 399)
            return "\n".join(f"{i:5d}  {lines[i - 1]}" for i in range(s, e + 1)) + (f"\n... (전체 {len(lines)}줄)" if e < len(lines) else "")
        return f"오류: 알 수 없는 도구 {name}"
    except Exception as ex:  # noqa: BLE001
        return f"오류: {ex}"


# H1 (도구 응답 크기 제한): 도구 정의는 H0 와 같고 출력만 다르다. 끝을 글자 수로 자르는 대신 토큰 예산 안에서
# 범위를 끊고 다음 범위를 안내한다. 코드 글자 / 토큰 비 3.0 (서버 count_tokens 로 M0 · packaging 에서 확인 후 고정).
PAGE_TOKENS = 2500
CHARS_PER_TOKEN = 3.0
GREP_HITS = 40
LIST_FILES = 100


def run_tool_paged(root: Path, name: str, args: dict) -> str:
    try:
        if name == "list_files":
            fs = _files(root, args.get("pattern") or "*")
            if not fs:
                return "(없음)"
            more = f"\n... ({len(fs)}개 중 {LIST_FILES}개. pattern 을 좁혀라, 예: src/packaging/*.py)" if len(fs) > LIST_FILES else ""
            return "\n".join(fs[:LIST_FILES]) + more
        if name == "grep":
            rx = re.compile(args["pattern"])
            hits, total, files = [], 0, set()
            for rel in _files(root, args.get("path_glob") or "src/**/*.py"):
                lines = (root / rel).read_text(encoding="utf-8", errors="replace").splitlines()
                for i, line in enumerate(lines, 1):
                    if rx.search(line):
                        total += 1
                        files.add(rel)
                        if len(hits) < GREP_HITS:
                            prev = lines[i - 2].strip()[:80] if i > 1 else ""
                            hits.append(f"{rel}:{i}: {line.strip()[:160]}" + (f"   (앞 줄: {prev})" if prev else ""))
            if not hits:
                return "(일치 없음)"
            tail = (f"\n... 총 {total}건({len(files)}개 파일) 중 {GREP_HITS}건. pattern 이나 path_glob 를 좁히거나 "
                    "read_file(path, start_line=…) 로 해당 줄 근처를 읽어라" if total > GREP_HITS else f"\n(총 {total}건)")
            return "\n".join(hits) + tail
        if name == "read_file":
            p = (root / args["path"]).resolve()
            if root.resolve() not in p.parents or ".git" in p.parts or not p.is_file():
                return "오류: 읽을 수 없는 경로"
            lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
            s = max(1, int(args.get("start_line") or 1))
            want_e = min(len(lines), int(args.get("end_line") or len(lines)))
            budget, out, e = int(PAGE_TOKENS * CHARS_PER_TOKEN), [], s - 1
            for i in range(s, want_e + 1):
                ln = f"{i:5d}  {lines[i - 1]}"
                if out and sum(len(x) + 1 for x in out) + len(ln) > budget:
                    break
                out.append(ln)
                e = i
            if s > len(lines):
                return f"오류: start_line {s} 이 파일 길이({len(lines)}줄)를 넘는다"
            hint = (f"\n... (줄 {s}~{e} / 전체 {len(lines)}줄. 이어 읽기: read_file(path=\"{args['path']}\", start_line={e + 1}))"
                    if e < len(lines) else f"\n(파일 끝, 전체 {len(lines)}줄)")
            return "\n".join(out) + hint
        return f"오류: 알 수 없는 도구 {name}"
    except Exception as ex:  # noqa: BLE001
        return f"오류: {ex}"


def chat_once(base_url: str, api_key: str, messages: list, max_tokens: int, timeout: float, tools=None) -> tuple[dict, float]:
    body = {"model": "strata", "stream": False, "max_tokens": max_tokens, "messages": messages, **rb.SAMPLING, **rb.EXTRA_BODY}
    if tools:
        body["tools"] = tools
    req = urllib.request.Request(base_url.rstrip("/") + "/v1/chat/completions", data=rb.canon(body), method="POST",
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"})
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read().decode("utf-8"))
    return data, (time.perf_counter() - t0) * 1000


# ── 메인 ───────────────────────────────────────────────────────────────────
def base_row(a, rid: str, workload: str, env_sha: str, commit: str, dirty: str, cfg_sha: str, engine_commit: str) -> dict:
    return {"run_id": rid, "config_id": "X3", "phase": "train" if getattr(a, "task_set", "") == "h15" else "eval",   # 12-08 H15: 학습 굴림은 판정 집계에서 빠지게
            "origin": "local", "workload": workload, "model_id": a.model_id,
            "model_sha256": a.model_sha256, "engine_commit": engine_commit, "settings_id": a.settings_id, "ctx": a.ctx, "parallel": 1,
            "kv": "fp32", "mtp": "on", "thinking": "on", "cache_state": "cold", "git_commit": commit, "git_dirty": dirty,
            "config_sha256": cfg_sha, "env_sha256": env_sha}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["preload", "navigate"], required=True)
    ap.add_argument("--ctx", type=int, default=32768)
    ap.add_argument("--force-at", type=int, default=None, help="강제 마지막 턴 문턱(입력 토큰). 기본: 32K 는 22,272(기존), 그 밖은 ctx - budget - 2048")
    ap.add_argument("--budget", type=int, default=8192)
    ap.add_argument("--inputs", type=int, nargs="+", default=[0, 16384, 24320], help="preload 목표 입력 토큰. 0 = 필수 파일만")
    ap.add_argument("--tasks", nargs="+", default=["dg_group_names", "marker_extras", "version_bump"])
    ap.add_argument("--task-set", choices=["x3", "y", "t", "h15", *[f"final-{k}" for k in FINAL_REPOS]], default="x3", help="11-23: y = Y 세트(configs/eval/y-set, 과제별 저장소 · setup_patch · 돌연변이 채점)")
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--rep-start", type=int, default=1, help="반복 번호 시작 (H0 · H1 을 번갈아 돌릴 때 _r<n> 이 겹치지 않게)")
    ap.add_argument("--prefix", default="x3")
    ap.add_argument("--max-steps", type=int, default=None, help="도구 호출 상한. 기본 20 (--effort 가 있으면 그 값)")
    ap.add_argument("--effort", choices=["none", *EFFORT_LEVELS], default="none",
                    help="11-22 노력치: 강제 턴 문턱 · 호출 상한 묶음. low 22,272/12 · medium 22,272/20 · high ctx-budget-2048/20 · xhigh ctx-budget-2048/30")
    ap.add_argument("--harness", default="H0", help="하네스 후보 ID (H0 = nav-v3 기준선: edit_file · 재요청 1회 · 글자 수 자르기 12,000)")
    ap.add_argument("--tool-out", choices=["chars", "paged"], default="chars", help="H0 chars(글자 수 자르기) / H1 paged(토큰 예산 범위 · 다음 범위 안내)")
    ap.add_argument("--reasoning-echo", choices=["none", "all", "last"], default="none", help="H2: 이전 assistant 답의 reasoning_content 를 다시 보냄 (T-013)")
    ap.add_argument("--final-turn", choices=["none", "edit"], default="none", help="강제 마지막 턴: none = 도구 없이 텍스트 편집 블록(H0) / edit = edit_file 만 남김(H4)")
    ap.add_argument("--reread-guard", choices=["off", "on"], default="off", help="C1: 같은 범위 · 같은 내용 재읽기는 안내만 (H0 = off)")
    ap.add_argument("--edit-hint", choices=["off", "on"], default="off", help="H6: edit_file 0회 일치 때 가장 비슷한 원문을 돌려줌 (H0 = off)")
    ap.add_argument("--edit-apply", choices=["strict", "lenient"], default="strict",
                    help="H7: lenient = 들여쓰기 이동 · 줄 끝 공백 무시 · 텍스트 edit_file 호출 받기 · 여러 곳 일치 줄 번호 (H0 = strict)")
    ap.add_argument("--edit-strip", choices=["on", "off"], default="off", help="H9: lenient 마지막 단계로 줄마다 앞뒤 공백 무시 한 곳 일치(--edit-apply lenient 와 함께)")
    ap.add_argument("--h11", choices=["on", "off"], default="off", help="H11 (11-24): 편집 뒤 새로 생긴 정의 안 된 이름 · 중복 정의 경고만(H8 의 편집 검사)")
    ap.add_argument("--h10", choices=["on", "off"], default="off", help="H10 (11-24): 이미 적용된 블록 · 관대한 적용 문법 깨짐 거절 · 자기가 만든 파일 다시 쓰기")
    ap.add_argument("--syntax-check", choices=["off", "on"], default="off", help="T1 (11-22): .py 편집이 파싱되지 않으면 쓰지 않고 줄 번호를 알려 줌 (H7 = off)")
    ap.add_argument("--code-tools", choices=["off", "on"], default="off", help="T2 (11-22): outline · read_symbol 도구를 줌 (H7 = off)")
    ap.add_argument("--h8", choices=["off", "on"], default="off",
                    help="H8 (11-23): 편집 검사 · 남은 턴 알림 · 끝 검사 + 요구사항 체크 턴(예산 밖 도구 턴 최대 2), T1 포함 (H7 = off)")
    ap.add_argument("--mask", choices=["off", "on"], default="off",
                    help="L2 (25-4): 입력이 MASK_AT 를 넘으면 오래된 큰 도구 결과를 자리표시로 바꿈 (H0 = off)")
    ap.add_argument("--run-tests", choices=["off", "on", "tests-only"], default="off", help="Q15: 공개 테스트 도구 run_tests 를 줌 (H0 = off). tests-only = H13a, 테스트 작성 과제만")
    ap.add_argument("--playbook", default=None, help="H15: 플레이북 파일(과제 본문 뒤 '작업 지침' 절로 넣음, navigate 만). 기본 없음")
    ap.add_argument("--h13b", choices=["off", "on"], default="off", help="H13b: 테스트 작성 과제에서 끝내기 전 쓴 테스트를 원본에서 한 번 확인 (--run-tests tests-only 필요)")
    ap.add_argument("--preload-targets", choices=["off", "on"], default="off",
                    help="12-02 (docs/ontology-index-20261202.md): 과제 지시문에 이름이 나오는 함수를 필수 파일에서 찾아 본문(줄 번호)을 첫 메시지에 넣음. 숨은 테스트 · 정답 패치는 쓰지 않음")
    ap.add_argument("--sampling", choices=sorted(SAMPLING_SETS), default="card-general",
                    help="샘플링 세트 (S1): card-general = 1.0/0.95/20/presence 1.5 (기본, 지금) · card-coding = 0.6/0.95/20/presence 0")
    ap.add_argument("--seed-per-rep", action="store_true",
                    help="회차 i 의 seed = 42 + i - 1 (끄면 모든 회차 42). 두 조건을 같은 --rep-start 로 돌리면 같은 seed 로 짝지어진다")
    ap.add_argument("--reasoning-budget", type=int, default=0, help="요청 reasoning_budget_tokens (0 = 서버 answer_room, S0)")
    ap.add_argument("--engine-id", default="E0", choices=["E0", "E1", "E2", "E3"],
                    help="원장 run id 의 엔진 구성 (E1 = q36 턴 체크포인트, docs/e1-turn-ckpt-plan-20261122.md). 서버 실행 파일과 맞아야 한다")
    ap.add_argument("--settings-id", default="S0", help="원장 settings_id (S0 = answer_room, S1T3 = thinking 3,072 등)")
    ap.add_argument("--base-url", default="http://127.0.0.1:8080")
    ap.add_argument("--timeout", type=float, default=1800)
    ap.add_argument("--chars-per-token", type=float, default=3.2)
    # 11-21 Q1 G3: 후보 모델(M1a · M1b ...). 서버 설정의 모델 파일 이름이 이 ID 와 맞아야 한다(serve-ctx.ps1 -Model)
    ap.add_argument("--model-id", default="M0", help="원장 model_id · 실행 이름 (M0 = Unsloth UD-Q4_K_XL)")
    ap.add_argument("--model-sha256", default=None, help="M0 가 아니면 필수 (모델 파일 sha256)")
    a = ap.parse_args()
    PB = load_playbook(Path(a.playbook)) if a.playbook else None   # H15
    if PB and a.mode != "navigate":
        raise SystemExit("--playbook 은 navigate 모드에서만 쓴다")
    if a.model_id == "M0":
        a.model_sha256 = a.model_sha256 or M0_SHA
        assert a.model_sha256 == M0_SHA, "M0 sha256 이 다르다"
    else:
        assert a.model_sha256 and re.fullmatch(r"[0-9a-f]{64}", a.model_sha256), "--model-sha256 이 필요하다"
    apply_sampling(a.sampling)
    if a.reasoning_budget:
        rb.EXTRA_BODY["reasoning_budget_tokens"] = a.reasoning_budget
    assert (a.settings_id == "S0") == (not a.reasoning_budget), "settings_id 와 reasoning_budget 이 맞지 않는다"
    resolve_effort(a)
    force_note = {} if (a.ctx == 32768 and a.force_at == 24320 - 2048) else {"force_at": a.force_at}
    if a.effort != "none":
        force_note.update({"effort": a.effort, "force_at": a.force_at})
    global EDIT_HINT, EDIT_APPLY, SYNTAX_CHECK, H8, EDIT_STRIP, TASKS, WRITE_ALLOW, SRC, COMMIT, PYX, REPO_LABEL, H10, H11
    TASKS = TASK_SETS[a.task_set]
    EDIT_HINT = a.edit_hint == "on"
    EDIT_APPLY = a.edit_apply
    EDIT_STRIP = a.edit_strip == "on"
    H10 = a.h10 == "on"
    H11 = a.h11 == "on"
    if EDIT_STRIP and EDIT_APPLY != "lenient":
        raise SystemExit("--edit-strip on 은 --edit-apply lenient 와 함께만")
    SYNTAX_CHECK = a.syntax_check == "on"
    H8 = a.h8 == "on"
    if H8:
        SYNTAX_CHECK = True   # H8 은 T1(편집 직후 문법 검사)을 포함한다

    api_key = os.environ.get("STRATA_API_KEY", "strata-local")
    engine_dir = Path(r"C:\strata-lab\engine")
    server_cfg = json.loads((engine_dir / f"strata-qwen36-ctx{a.ctx}.json").read_text(encoding="utf-8"))
    model_file = Path(server_cfg["args"][server_cfg["args"].index("--native") + 1]).name
    want = "UD-Q4_K_XL.gguf" if a.model_id == "M0" else f"-{a.model_id.upper()}.gguf"
    assert model_file.endswith(want), f"서버 모델 {model_file} 이 --model-id {a.model_id} 와 맞지 않는다"
    exe = Path(server_cfg["exe"])
    _mark = {"E0": None, "E1": "engine-e1", "E2": "engine-e2", "E3": "engine-e2"}   # 11-24 E3: E2 빌드 + 턴 체크포인트(serve-ctx -Engine E3)   # 11-23 E2: E2a 디코드 어텐션 빌드(serve-ctx -Engine E2 가 STRATA_Q36_GQA_DECODE=1)
    _low = str(exe).lower()
    assert ((_mark[a.engine_id] in _low) if _mark[a.engine_id] else not any(m in _low for m in ("engine-e1", "engine-e2"))), f"--engine-id {a.engine_id} 와 서버 실행 파일 {exe} 이 맞지 않는다"
    exe_root = next((p for p in exe.parents if (p / ".git").exists()), engine_dir)   # 11-22: 실행 파일이 나온 엔진 체크아웃의 커밋
    engine_commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=exe_root, capture_output=True, text=True).stdout.strip()
    env = {"engine_commit": engine_commit, "engine_exe_sha256": rb.sha256_bytes(Path(server_cfg["exe"]).read_bytes()),
           "packaging_commit": COMMIT, "test_python": subprocess.run([PYX, "-V"], capture_output=True, text=True).stdout.strip(),
           "test_env_freeze_sha256": freeze_sha(PYX)}
    env_sha = rb.sha256_bytes(rb.canon(env))
    commit, dirty = rb.git("rev-parse", "HEAD"), rb.code_dirty()
    k = a.ctx // 1024

    for task in a.tasks:
        tcfg = json.loads((TASKS / task / "task.json").read_text(encoding="utf-8"))
        WRITE_ALLOW = set(tcfg.get("write_allow", []))
        setup = (TASKS / task / tcfg["setup_patch"]) if tcfg.get("setup_patch") else None
        if a.task_set != "x3":   # y · final-*: 과제마다 저장소 · setup_patch
            use_repo(tcfg.get("repo", "packaging"))
            env = {"engine_commit": engine_commit, "engine_exe_sha256": env["engine_exe_sha256"], "repo": tcfg.get("repo", "packaging"),
                   "repo_commit": COMMIT, "test_python": subprocess.run([PYX, "-V"], capture_output=True, text=True).stdout.strip(),
                   "test_env_freeze_sha256": freeze_sha(PYX)}
            env_sha = rb.sha256_bytes(rb.canon(env))
        if tcfg.get("grade") == "mutants":
            hidden_total = len(list((TASKS / task / "private" / "mutants").glob("*.patch")))
        else:
            hidden_src = (TASKS / task / "private" / "test_x3_hidden.py").read_text(encoding="utf-8")
            hidden_total = len(re.findall(r"^def test_", hidden_src, flags=re.M))  # 매개변수화 전 함수 수 (아래에서 실제 수로 교체)
            probe = fresh_copy(f"{task}-count", setup)
            (probe / "tests").mkdir(exist_ok=True)
            shutil.copy(TASKS / task / "private" / "test_x3_hidden.py", probe / "tests" / "test_x3_hidden.py")
            c = subprocess.run([PYX, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", "-o", "addopts=", "tests/test_x3_hidden.py"],
                               cwd=probe, capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(probe / "src")})
            if m := re.search(r"(\d+) tests? collected", c.stdout):
                hidden_total = int(m.group(1))

        conds = a.inputs if a.mode == "preload" else [0]
        for target in conds:
            for i in range(a.rep_start, a.rep_start + a.repeat):
                if a.seed_per_rep:
                    rb.SAMPLING["seed"] = SEED_BASE + i - 1
                tag = (f"in{round(target / 1024)}k" if target else "inreq") if a.mode == "preload" else "nav"
                run_name = f"{a.prefix}_{a.model_id.lower()}_{a.engine_id.lower()}_s0_ctx{k}k_{tag}_{task}"
                run_dir = rb.ROOT / "experiments" / "runs" / run_name
                run_dir.mkdir(parents=True, exist_ok=True)
                root = fresh_copy(f"{run_name}_r{i}", setup)
                if a.mode == "preload":
                    prompt = build_preload(root, tcfg, 0)
                    exact = count_tokens(a.base_url, api_key, prompt, a.timeout)
                    if target and exact and target > exact:
                        cpt = a.chars_per_token
                        for _ in range(3):
                            prompt = build_preload(root, tcfg, int((target - exact) * cpt))
                            got = count_tokens(a.base_url, api_key, prompt, a.timeout)
                            if not got or abs(got - target) <= max(64, target // 100):
                                break
                            cpt *= (target - exact) / max(1, got - exact) if got > exact else 1.5
                        exact = got
                    cfg = {"task": task, "mode": "preload", "commit": COMMIT, "prompt_sha256": rb.sha256_bytes(prompt.encode()),
                           "input_target": target, "prompt_tokens_exact": exact, "required_files": tcfg["required_files"],
                           "pad_pool": PAD_POOL, "budget": a.budget, "sampling": rb.SAMPLING, **({"seed_policy": SEED_POLICY} if a.seed_per_rep else {}), "server_config": server_cfg,
                           "thinking_cap": a.reasoning_budget or a.budget - min(max(512, a.budget // 4), a.budget // 2),
                           "thinking_cap_source": "request" if a.reasoning_budget else "answer_room",
                           "repair_feedback": "public regress log + hidden pass count only (T-014)"}
                    cfg_sha = rb.sha256_bytes(rb.canon(cfg))
                    (run_dir / "config.json").write_bytes(rb.canon(cfg))
                    (run_dir / "env.json").write_bytes(rb.canon(env))
                    t_start = time.perf_counter()
                    # 1차 시도
                    rid1 = f"{run_name}_a1_r{i}"
                    row, res = rb.measure(a.base_url, api_key, prompt, a.budget, a.timeout, server_cfg,
                                          base_row(a, rid1, f"x3-preload-{task}", env_sha, commit, dirty, cfg_sha, engine_commit))
                    ans1 = res.get("answer", "") if row.get("status") == "ok" else ""
                    applied, errs = apply_edits(root, ans1, tcfg["required_files"])
                    fmt1 = fmt_note()
                    gr = safe_grade(root, tcfg, hidden_total) if applied else None
                    et = error_type(applied, errs, gr)
                    row["tests_passed"] = gr["hidden"] if gr else f"0/{hidden_total}"
                    t_model1 = float(row.get("total_ms") or 0)
                    t_tools1 = gr["tools_ms"] if gr else 0.0
                    row["note"] = (f"{row.get('note', '')}; x3 attempt 1; edits {applied} ({'; '.join(errs) or 'ok'}); "
                                   f"regress {gr['regress'] if gr else 'NA'}; error_type {et}; {fmt1}; model_ms {t_model1:.0f}; tools_ms {t_tools1:.0f}")
                    rb.write_row(row)
                    (run_dir / f"answer_a1_r{i}.md").write_text(ans1, encoding="utf-8")
                    summary = {"run": run_name, "r": i, "a1": et, "a1_hidden": row["tests_passed"], "input": row.get("input_tokens")}
                    # 보완 1회
                    if et not in ("pass", "grade_error"):   # grade_error 는 보완 요청을 보내지 않는다(모델 탓이 아님)
                        log = repair_feedback(errs, gr)
                        msgs = [{"role": "user", "content": prompt}, {"role": "assistant", "content": ans1 or "(답 없음)"},
                                {"role": "user", "content": "위 편집을 적용하고 테스트를 돌린 결과다. 한 번만 고칠 기회가 있다. "
                                 "이미 적용된 상태의 파일을 기준으로 추가 편집 블록을 제시하라.\n\n```\n" + log + "\n```\n\n" + FORMAT}]
                        est_in = int(row.get("input_tokens") or exact or 0) + len(ans1) // 3 + len(log) // 3 + 400
                        budget2 = max(1024, min(a.budget, a.ctx - est_in - 256))
                        rid2 = f"{run_name}_a2_r{i}"
                        row2, res2 = rb.measure(a.base_url, api_key, msgs, budget2, a.timeout, server_cfg,
                                                base_row(a, rid2, f"x3-preload-{task}", env_sha, commit, dirty, cfg_sha, engine_commit),
                                                extra_cols=None)
                        ans2 = res2.get("answer", "") if row2.get("status") == "ok" else ""
                        applied2, errs2 = apply_edits(root, ans2, tcfg["required_files"])
                        fmt2 = fmt_note()
                        gr2 = safe_grade(root, tcfg, hidden_total) if (applied2 or applied) else None
                        et2 = error_type(applied2 or applied, errs2, gr2)
                        row2["tests_passed"] = gr2["hidden"] if gr2 else f"0/{hidden_total}"
                        t_model2 = float(row2.get("total_ms") or 0)
                        t_tools2 = gr2["tools_ms"] if gr2 else 0.0
                        row2["note"] = (f"{row2.get('note', '')}; x3 attempt 2 (repair, budget {budget2}); edits {applied2} "
                                        f"({'; '.join(errs2) or 'ok'}); regress {gr2['regress'] if gr2 else 'NA'}; error_type {et2}; {fmt2}; "
                                        f"model_ms {t_model1 + t_model2:.0f}; tools_ms {t_tools1 + t_tools2:.0f}; "
                                        f"to_pass_ms {(time.perf_counter() - t_start) * 1000:.0f}" + ("" if et2 == "pass" else " (not passed)"))
                        rb.write_row(row2)
                        (run_dir / f"answer_a2_r{i}.md").write_text(ans2, encoding="utf-8")
                        (run_dir / f"log_a1_r{i}.txt").write_text(log, encoding="utf-8")          # 모델에 준 그대로
                        if gr:
                            (run_dir / f"grade_full_a1_r{i}.txt").write_text(gr["log_full"], encoding="utf-8")   # 채점 기록 (모델 미전달)
                        summary.update({"a2": et2, "a2_hidden": row2["tests_passed"], "budget2": budget2})
                    else:
                        summary["to_pass_ms"] = round((time.perf_counter() - t_start) * 1000)
                    print(json.dumps(summary, ensure_ascii=False), flush=True)
                else:
                    # navigate
                    task_txt = (TASKS / task / "prompt.md").read_text(encoding="utf-8")
                    rt_on = run_tests_mode(a.run_tests, tcfg)   # H13a: tests-only 면 테스트 작성 과제만
                    rt_t = rt_on and tcfg.get("grade") == "mutants" and a.run_tests == "tests-only"
                    sys_txt = ("너는 pypa/packaging 저장소(고정 커밋)에서 작업하는 코딩 에이전트다. 파일은 미리 주어지지 않는다. "
                               "list_files · grep · read_file 도구로 필요한 코드를 찾아 읽고, edit_file 도구로 직접 고쳐라.")
                    sys_txt = sys_txt.replace("pypa/packaging", REPO_LABEL, 1)   # Y 세트: 과제 저장소 이름
                    pre_txt, pre_syms, pre_tok = (preload_targets(root, tcfg["required_files"], task_txt, PRELOAD_MAX_TOKENS)
                                                  if a.preload_targets == "on" else ("", [], 0))
                    msgs = [{"role": "system", "content": sys_txt}, {"role": "user", "content": "### 과제\n" + task_txt + "\n\n" + playbook_block(PB) + (pre_txt + "\n\n" if pre_txt else "") + NAV_FORMAT + ("\n" + CODE_TOOLS_NOTE if a.code_tools == "on" else "") + ("\n" + (RUN_TESTS_NOTE_T if rt_t else RUN_TESTS_NOTE) if rt_on else "")}]
                    cfg = {"task": task, "mode": "navigate", "harness": a.harness, **({"playbook_sha256": PB["sha256"], "playbook_chars": PB["chars"]} if PB else {}), "commit": COMMIT, "tool_out_limit": TOOL_OUT_LIMIT,
                           "tool_out": a.tool_out, "reasoning_echo": a.reasoning_echo, "reasoning_budget": a.reasoning_budget or "answer_room", "final_turn": a.final_turn, "force_edit_turns": FORCE_EDIT_TURNS, **({"page_tokens": PAGE_TOKENS, "chars_per_token": CHARS_PER_TOKEN, "grep_hits": GREP_HITS,
                                                       "list_files": LIST_FILES} if a.tool_out == "paged" else {}),
                           "tools": NAV_TOOLS + (CODE_TOOLS if a.code_tools == "on" else []) + ([RUN_TESTS_TOOL] if rt_on else []), "max_steps": a.max_steps, "budget": a.budget, "sampling": rb.SAMPLING, **({"seed_policy": SEED_POLICY} if a.seed_per_rep else {}), "server_config": server_cfg, **({"run_tests": "on", "run_tests_timeout": RUN_TESTS_TIMEOUT} if rt_on else {}), **({"run_tests_mode": "tests-only", "run_tests_note": RUN_TESTS_NOTE_T} if rt_t else {}), **({"h13b": "on", "h13b_extra": H13B_EXTRA} if rt_t and a.h13b == "on" else {}), **({"edit_hint": "on", "edit_hint_lines": EDIT_HINT_LINES} if a.edit_hint == "on" else {}), **({"edit_apply": "lenient", "indent_shift_max": INDENT_SHIFT_MAX} if a.edit_apply == "lenient" else {}), **({"edit_strip": "on"} if a.edit_strip == "on" else {}), **({"h10": "on"} if a.h10 == "on" else {}), **({"h11": "on"} if a.h11 == "on" else {}), **({"mask": "on", "mask_at": MASK_AT, "mask_to": MASK_TO, "mask_keep": MASK_KEEP, "mask_min_chars": MASK_MIN_CHARS} if a.mask == "on" else {}),**force_note, **({"reread_guard": "on"} if a.reread_guard == "on" else {}), **({"syntax_check": "on", "syntax_context": SYNTAX_CONTEXT} if a.syntax_check == "on" else {}), **({"code_tools": "on", "code_tools_note": CODE_TOOLS_NOTE, "outline_max": OUTLINE_MAX, "symbol_max_lines": SYMBOL_MAX_LINES} if a.code_tools == "on" else {}), **({"preload_targets": "on", "preload_max_tokens": PRELOAD_MAX_TOKENS, "preload_symbols": pre_syms} if a.preload_targets == "on" else {}), **({"h8": "on", "h8_extra": H8G.H8_EXTRA, "h8_notice_left": H8G.H8_NOTICE_LEFT, "h8_test_timeout": H8G.TEST_TIMEOUT, "syntax_check": "on", "syntax_context": SYNTAX_CONTEXT} if a.h8 == "on" else {})}
                    if a.task_set != "x3":
                        cfg.update({"task_set": a.task_set, "repo": tcfg.get("repo", "packaging"), "setup_patch": tcfg.get("setup_patch"),
                                    "grade": tcfg.get("grade", "hidden"), "write_allow": sorted(WRITE_ALLOW)})
                    cfg_sha = rb.sha256_bytes(rb.canon(cfg))
                    (run_dir / "config.json").write_bytes(rb.canon(cfg))
                    (run_dir / "env.json").write_bytes(rb.canon(env))
                    t_wall = time.perf_counter()
                    a.run_tests_fn = make_run_tests(tcfg["regress"], tcfg["test_file"] if rt_t else None) if rt_on else None
                    a.h13b_file = tcfg["test_file"] if rt_t and a.h13b == "on" else None
                    a.h8_task, a.h8_regress = task_txt, list(tcfg["regress"])   # H8 끝 검사: 지시문 원문 · 공개 회귀 테스트 파일
                    CREATED_FILES.clear()   # H10 c: 실행마다
                    nr = navigate_loop(root, msgs, a, api_key, deny=TEST_DIRS)
                    tool_log, final, last_in = nr["tool_log"], nr["final"], nr["last_in"]
                    read = nav_read_ok(tool_log)
                    found = [f for f in tcfg["required_files"] if f in read]
                    applied, errs, fmtn = nav_apply_final(root, nr, sorted(p for p in read if p), TEST_DIRS)
                    gr = safe_grade(root, tcfg, hidden_total) if applied else None
                    wall_ms = (time.perf_counter() - t_wall) * 1000
                    (run_dir / f"turns_r{i}.json").write_text(json.dumps(nr["turns"], ensure_ascii=False, indent=1), encoding="utf-8")
                    (run_dir / f"reasoning_r{i}.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in nr["reasoning"]), encoding="utf-8")
                    et = error_type(applied, errs, gr)
                    rid = f"{run_name}_r{i}"
                    row = base_row(a, rid, f"x3-navigate-{task}", env_sha, commit, dirty, cfg_sha, engine_commit)
                    row.update({"ts_utc": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                "status": nr["status"], "input_tokens": last_in, "max_tokens": a.budget, "output_tokens": nr["out_tok"],
                                "answer_reached": 1 if (final.strip() or nr["edit_ok"]) else 0,
                                "tests_passed": gr["hidden"] if gr else f"0/{hidden_total}",
                                "total_ms": round(nr["model_ms"], 1), "note": (f"x3 navigate v2 (edit_file); steps {len(tool_log)} tool calls; required read "
                                f"{len(found)}/{len(tcfg['required_files'])} ({', '.join(found)}); edit_file ok {nr['edit_ok']} fail {nr['edit_fail']}; "
                                f"text_tool_calls {nr['fake_calls']}; edits {applied} ({'; '.join(errs) or 'ok'}); "
                                f"regress {gr['regress'] if gr else 'NA'}; error_type {et}; {fmtn}; model_ms {nr['model_ms']:.0f}; "
                                f"tool_exec_ms {nr['tool_ms']:.0f}; tests_ms {gr['tools_ms'] if gr else 0:.0f}; harness {a.harness}; "
                                + (f"preload {len(pre_syms)} syms ~{pre_tok} tok; " if a.preload_targets == "on" else "")
                                + nav_summary(nr, wall_ms, gr["tools_ms"] if gr else 0) + "; total_ms = model calls only")})
                    for col in rb.load_columns() if hasattr(rb, "load_columns") else []:
                        row.setdefault(col, "NA")
                    rb.write_row(row)
                    (run_dir / f"answer_r{i}.md").write_text(final, encoding="utf-8")
                    (run_dir / f"tools_r{i}.json").write_text(json.dumps(tool_log, ensure_ascii=False, indent=1), encoding="utf-8")
                    if a.task_set == "h15":   # 12-08 H15: 반성 단계가 읽는 채점 결과(학습 세트만, 숨은 테스트 로그 포함)
                        (run_dir / f"grade_r{i}.json").write_text(json.dumps({"error_type": et, "hidden": row["tests_passed"], "public": gr["log"] if gr else "",
                                                                              "full": gr["log_full"] if gr else "", "edit_errors": errs}, ensure_ascii=False, indent=1), encoding="utf-8")
                    if nr.get("h8") and nr["h8"]["state"] != "off":
                        (run_dir / f"h8_r{i}.json").write_text(json.dumps(nr["h8"], ensure_ascii=False, indent=1), encoding="utf-8")
                    if nr.get("mask_log"):
                        (run_dir / f"mask_r{i}.json").write_text(json.dumps(nr["mask_log"], ensure_ascii=False, indent=1), encoding="utf-8")
                    print(json.dumps({"run": rid, "tool_calls": len(tool_log), "required_read": f"{len(found)}/{len(tcfg['required_files'])}",
                                      "edit_ok": nr["edit_ok"], "edit_fail": nr["edit_fail"], "text_calls": nr["fake_calls"],
                                      "bad_json": nr["bad_json"], "tool_errors": nr["tool_errors"], "wall_s": round(wall_ms / 1000),
                                      "error_type": et, "hidden": row["tests_passed"], "last_input": last_in,
                                      "think_wraps": nr["think_wraps"], "think_tok_est": think_est(nr)[0],
                                      **({"masks": nr["masks"], "masked_chars": nr["masked_chars"]} if nr.get("masks") else {}), **({"syntax_rejects": nr["syntax_rejects"]} if SYNTAX_CHECK else {}), **({"code_tool_calls": nr["code_tool_calls"]} if nr.get("code_tool_calls") else {}), **({"h8": nr["h8"]["trigger"], "h8_flags": nr["h8"]["gate_flags"], "h8_extra": nr["h8"]["extra_tool_turns"], "h8_warn": nr["h8"]["edit_warnings"]} if nr.get("h8") and nr["h8"]["state"] != "off" else {})}, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
