"""로컬 LLM 워커 — 지휘자(Claude Code · Codex 등)가 넘긴 작은 코딩 작업 하나를 STRATA 로 처리하고 diff 를 돌려준다.

지휘자가 큰 일을 X3 크기 티켓(파일 1~3개, 수십 줄, 명세 · 테스트 기준이 분명한 것)으로 쪼개 넘기는 용도다.
하네스는 X3 의 탐색 루프(scripts/bench/run_x3.py navigate_loop)를 그대로 쓴다. 설정은 configs/worker.json
(H3 · 채택 확인 뒤 채택안으로 바꾼다).

흐름: 서버 확인 → 대상 저장소의 커밋을 별도 작업 트리로 꺼냄(원본 작업 트리는 건드리지 않음) → 탐색 · 수정 루프 →
(test_cmd 가 있으면) 테스트 → 실패하면 다시 시도 → diff · 테스트 결과 · 통계 반환. 원시 기록은
work/worker/logs/<id>.json (git 제외).
다시 시도(11-22, docs/effort-20261122.md): retry=escalate 이면 노력치를 한 단계 올려 처음부터(실패한 변경은 버림),
retry=repair 이면 같은 노력치로 이전 diff · 테스트 로그를 주고 1회 보완(예전 방식).

    python scripts/worker/strata_worker.py --repo C:\\path\\to\\repo --task "..." [--files a.py b.py] [--test-cmd "..."]
    python scripts/worker/strata_worker.py --status

주의: 원본 저장소의 커밋되지 않은 변경은 작업 트리에 들어가지 않는다(지휘자가 먼저 커밋하거나 push 한다).
서버는 단일 슬롯이라 한 번에 한 작업만 돈다(잠금 파일).
11-24 A안(docs/delegation-20261124.md): 맡기기 전에 기계 확인(precheck: 파일 수 · 존재 · 크기 → rejected, 테스트 없음 등은 경고),
done 이 아니면 지휘자가 이어받을 안내(handoff)를 붙인다. 판단 기록은 work/worker/logs/route.jsonl.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import types
import urllib.request
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
sys.path.insert(0, str(LAB / "scripts" / "bench"))
sys.path.insert(0, str(HERE))
import run_x3 as x3  # noqa: E402
import symbol_index as si  # noqa: E402  (12-02 경량 색인: 위임 전 확인 · 범위 검사 · 대상 미리 넣기)

CFG_PATH = LAB / "configs" / "worker.json"
WORK = LAB / "work" / "worker"
LOGS = WORK / "logs"
LOCK = WORK / "busy.lock"
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", ".mypy_cache", ".pytest_cache", "dist", "build", ".tox"}
LOG_TAIL = 4000
DIFF_LIMIT = 60000

DEFAULTS = {"harness": "H0", "tool_out": "chars", "reasoning_echo": "none", "final_turn": "none", "max_steps": 20,
            "ctx": 32768, "budget": 8192, "timeout": 1800, "test_timeout": 600, "repair": 1,
            # 11-22: 채택 하네스 · 노력치(docs/effort-20261122.md). 파일에 없으면 예전과 같은 값
            "sampling": "card-general", "edit_apply": "strict", "effort": None, "max_effort": "xhigh", "retry": "repair",
            "syntax_check": "off", "code_tools": "off", "edit_strip": "off", "h10": "off", "h11": "off",
            # 12-02 경량 색인(docs/ontology-index-20261202.md). scope_check 는 모델 입력을 바꾸지 않는 사후 경고라 켜 둔다.
            # preload_targets 는 모델 입력을 바꾸므로 30회 짝 비교 전까지 끈다.
            "scope_check": "on", "preload_targets": "off", "preload_max_tokens": 6000,
            # 12-08 H13a(docs/h13-plan-20261207.md): tests-only = 테스트 작성 티켓에만 run_tests 도구(T 27/30 vs 8/30, Y3 3/5 vs 0/5)
            "run_tests_mode": "off"}


def load_cfg(override: dict | None = None) -> dict:
    cfg = dict(DEFAULTS)
    if CFG_PATH.is_file():
        cfg.update(json.loads(CFG_PATH.read_text(encoding="utf-8")))
    cfg.update(override or {})
    return cfg


def server_ctx(base: str) -> int | None:
    """서버 /health 의 max_context (노력치 high · xhigh 문턱을 실제 서버 크기에 맞춘다). 모르면 None."""
    try:
        with urllib.request.urlopen(base + "/health", timeout=5) as r:
            return int(json.loads(r.read().decode("utf-8")).get("max_context") or 0) or None
    except Exception:  # noqa: BLE001
        return None


def effort_ladder(start: str | None, cfg: dict, test_cmd: str | None, repair: bool | None) -> list:
    """시도마다 쓸 노력치. 재시도는 테스트가 있을 때만. escalate = 한 단계씩 올려 처음부터, repair = 같은 노력치로 보완(예전 방식)."""
    retry_on = bool(test_cmd) and (repair if repair is not None else bool(int(cfg["repair"])))
    if not retry_on:
        return [start]
    if cfg["retry"] == "escalate" and start is not None:
        lv = list(x3.EFFORT_LEVELS)
        top = max(lv.index(start), lv.index(cfg["max_effort"]))
        return lv[lv.index(start): top + 1] if top > lv.index(start) else [start]
    return [start] * (1 + max(1, int(cfg["repair"])))


def api_key() -> str:
    k = os.environ.get("STRATA_API_KEY", "")
    if not k:
        f = LAB / ".secrets" / "strata-api-key.txt"
        k = f.read_text(encoding="utf-8").strip() if f.is_file() else "strata-local"
    return k


def find_server(key: str) -> tuple[str | None, str]:
    """STRATA_BASE_URL → 루프백 → Tailscale 주소 순서로 /v1/models 를 확인한다 (serve-ctx -Host_ 로 띄웠으면 루프백이 안 열림)."""
    cands = [os.environ.get("STRATA_BASE_URL", ""), "http://127.0.0.1:8080"]
    last = ""
    for base in [c.rstrip("/") for c in cands if c]:
        try:
            req = urllib.request.Request(base + "/v1/models", headers={"Authorization": f"Bearer {key}"})
            with urllib.request.urlopen(req, timeout=5) as r:
                if r.status == 200:
                    return base, "ok"
        except Exception as ex:  # noqa: BLE001
            last = f"{base}: {ex}"
    return None, last


BENCH_RE = re.compile(r"night-chain|matrix-[a-z0-9]+\.ps1|run_(x3|swe|bench|coding)\.py", re.I)


def measuring() -> str | None:
    """측정 체인 · 러너가 떠 있으면 그 명령줄 일부. 같은 GPU · 서버를 쓰므로 워커는 그동안 돌지 않는다."""
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='powershell.exe' or Name='python.exe'\" | "
          "ForEach-Object { $_.CommandLine }")
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                             encoding="utf-8", errors="replace", timeout=30).stdout
    except Exception:  # noqa: BLE001
        return None
    for line in out.splitlines():
        if BENCH_RE.search(line) and "strata_worker" not in line:
            return line.strip()[:160]
    return None


# ── 범용 저장소용 도구 조정 (X3 도구는 packaging 기준 기본값이라 바꿔 끼운다) ─────────────
def _files(root: Path, pattern: str) -> list[str]:
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            rel = (Path(dirpath) / fn).relative_to(root).as_posix()
            if x3.fnmatch.fnmatch(rel, pattern):
                out.append(rel)
    return sorted(out)


def _with_default_glob(fn):
    def wrapped(root, name, args):
        if name == "grep" and isinstance(args, dict) and not args.get("path_glob"):
            args = {**args, "path_glob": "**/*"}
        return fn(root, name, args)
    return wrapped


x3._files = _files
x3.run_tool = _with_default_glob(x3.run_tool)
x3.run_tool_paged = _with_default_glob(x3.run_tool_paged)


# ── 작업 트리 ─────────────────────────────────────────────────────────────
def git(cwd: Path, *a, check=True) -> str:
    r = subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and r.returncode:
        raise RuntimeError(f"git {' '.join(a)}: {r.stderr.strip()[:400]}")
    return r.stdout


def make_tree(repo: str, ref: str | None, wid: str) -> tuple[Path, str, str]:
    """(작업 트리, 기준 커밋, 방식). 로컬 경로면 git worktree, URL 이면 clone."""
    dst = WORK / wid
    if re.match(r"^(https?://|git@|ssh://)", repo):
        git(WORK, "clone", "-q", "--filter=blob:none", repo, str(dst))
        if ref:
            git(dst, "checkout", "-q", "--detach", ref)
        kind = "clone"
    else:
        src = Path(repo).resolve()
        if not (src / ".git").exists():
            raise RuntimeError(f"git 저장소가 아니다: {src}")
        git(src, "worktree", "add", "-q", "--detach", str(dst), ref or "HEAD")
        kind = "worktree"
    return dst, git(dst, "rev-parse", "HEAD").strip(), kind


def drop_tree(worker_id: str) -> str:
    dst = WORK / worker_id
    if not dst.exists():
        return "없음"
    common = git(dst, "rev-parse", "--git-common-dir", check=False).strip()
    src = Path(common).resolve().parent if common and Path(common).is_absolute() else None
    if src and (dst / ".git").is_file():
        git(src, "worktree", "remove", "--force", str(dst), check=False)
    if dst.exists():
        subprocess.run(["cmd", "/c", "rmdir", "/s", "/q", str(dst)], capture_output=True)
    return "삭제" if not dst.exists() else "일부 남음"


def diff_of(root: Path) -> tuple[str, str]:
    spec = ["--", ".", ":(exclude,glob)**/__pycache__/**", ":(exclude,glob)**/*.pyc", ":(exclude,glob)**/.pytest_cache/**"]
    git(root, "add", "-A", "-N", *spec)   # 새 파일도 diff 에 나오게 (스테이징은 하지 않음). 캐시 파일은 뺀다
    return git(root, "diff", "--no-color", *spec), git(root, "diff", "--stat", "--no-color", *spec).strip()


def scope_of(root: Path, base: str, targets: dict | None) -> dict:
    """위임 뒤 범위 검사(12-02). diff_of 뒤에 부른다(새 파일도 A 로 보임). 실패해도 위임 결과는 그대로 돌려준다."""
    try:
        changed = []
        git(root, "add", "-A", "-N", "--", ".")   # 새 파일도 A 로 (스테이징은 하지 않음)
        for line in git(root, "diff", "--name-status", "--no-color").splitlines():
            st, _, path = line.partition("\t")
            if path and "__pycache__" not in path and not path.endswith(".pyc"):
                changed.append((st[:1], path.split("\t")[-1]))
        return si.scope_check(root, base, root, changed, targets)
    except Exception as ex:  # noqa: BLE001
        return {"warnings": [], "error": repr(ex)[:300]}


def run_tests(root: Path, cmd: str, timeout: int) -> dict:
    t0 = time.perf_counter()
    try:
        # 바이트코드를 쓰지 않는다: 보완 시도에서 같은 크기 · 같은 초에 고친 소스를 옛 .pyc 가 가리는 일을 막는다 (selftest 2 에서 확인)
        r = subprocess.run(cmd, cwd=root, shell=True, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=timeout, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        out, code = (r.stdout or "") + (r.stderr or ""), r.returncode
    except subprocess.TimeoutExpired as ex:
        out, code = f"(시간 초과 {timeout}초)\n" + str(ex.stdout or "")[-LOG_TAIL:], None
    return {"cmd": cmd, "exit_code": code, "passed": code == 0, "ms": round((time.perf_counter() - t0) * 1000),
            "tail": out[-LOG_TAIL:], "_full": out}


# ── 프롬프트 ──────────────────────────────────────────────────────────────
def preload_block(repo: str, ref: str, targets: dict | None, max_tokens: int) -> str:
    """티켓 첫 줄의 대상 함수 본문(줄 번호 포함)을 기준 커밋에서 꺼낸다. 큰 파일을 넘겨 읽다 문맥 한도에 닿는 일을 줄이려는 것.
    합계가 max_tokens 를 넘으면 그 함수부터 뺀다. 대상이 없으면 빈 문자열."""
    if not targets or not targets["symbols"]:
        return ""
    parts, used = [], 0
    for path, name in targets["symbols"]:
        src = si.read_src(repo, path, ref)
        if src is None:
            continue
        n = si.find_symbol({"nodes": si.index_source(path, src)[0]}, path, name)
        if not n:
            continue
        tok = si.span_tokens(src, [(n["start"], n["end"])])
        if used + tok > max_tokens:
            break
        used += tok
        parts.append(f"{path} {n['start']}-{n['end']}줄 ({n['qual']}):\n```python\n{si.numbered(src, n['start'], n['end'])}\n```")
    if not parts:
        return ""
    return ("### 대상 코드 (기준 커밋, 줄 번호 포함)\n" + "\n\n".join(parts) +
            "\n이 범위는 다시 읽지 않아도 된다. 다른 부분이 필요하면 read_file 로 본다.")


def build_msgs(repo_name: str, task: str, files: list[str], test_cmd: str | None, extra: str = "", code_tools: bool = False,
               preload: str = "", run_tests: bool = False) -> list:
    read_tools = "list_files · grep · read_file" + (" · outline · read_symbol" if code_tools else "")
    all_tools = read_tools + " · edit_file" + (" · run_tests" if run_tests else "")
    sys_txt = (f"너는 로컬 코딩 워커다. 저장소 {repo_name} 의 작업 트리에서 주어진 작업 하나만 한다. 파일은 미리 주어지지 않는다. "
               f"{read_tools} 도구로 필요한 코드를 찾아 읽고, edit_file 도구로 직접 고쳐라. "
               "작업에 필요한 파일만 고치고, 관계없는 정리 · 리팩터링 · 서식 변경은 하지 마라.")
    parts = ["### 작업\n" + task.strip()]
    if files:
        parts.append("### 먼저 볼 파일\n" + "\n".join(f"- {f}" for f in files))
    if preload:
        parts.append(preload)
    if test_cmd:
        parts.append(f"### 확인\n수정이 끝나면 하네스가 `{test_cmd}` 를 돌려 확인한다. "
                     + ("너는 셸 명령은 실행할 수 없고, 테스트는 run_tests 도구로 돌린다." if run_tests else "너는 명령을 실행할 수 없다."))
    if extra:
        parts.append(extra)
    parts.append(f"수정은 edit_file 도구로 직접 하라(필요하면 여러 번). 사용할 수 있는 도구는 {all_tools} 뿐이다. "
                 "수정을 마쳤으면 도구 없이 무엇을 바꿨는지 짧게 답하고 끝내라.")
    if run_tests:
        parts.append(x3.RUN_TESTS_NOTE_T)
    if code_tools:
        parts.append(x3.CODE_TOOLS_NOTE)
    return [{"role": "system", "content": sys_txt}, {"role": "user", "content": "\n\n".join(parts)}]


def loop_args(cfg: dict, base: str, max_steps: int | None, ctx: int | None = None, effort: str | None = None) -> types.SimpleNamespace:
    """effort 가 있으면 run_x3.resolve_effort 로 문턱 · 호출 상한을 정한다(X3 측정과 같은 규칙). max_steps 를 직접 주면 호출 상한만 덮는다."""
    a = types.SimpleNamespace(base_url=base, ctx=ctx or cfg["ctx"], budget=cfg["budget"], timeout=cfg["timeout"],
                              max_steps=None, force_at=None, effort=effort or "none", tool_out=cfg["tool_out"],
                              reasoning_echo=cfg["reasoning_echo"], final_turn=cfg["final_turn"], code_tools=cfg["code_tools"])
    if effort is None:
        a.max_steps = cfg["max_steps"]
        a.force_at = a.ctx - cfg["budget"] - 2048        # 예전 워커와 같음 (노력치를 안 쓸 때)
    else:
        x3.resolve_effort(a)
    if max_steps:
        a.max_steps = max_steps
    return a


def apply_harness(cfg: dict) -> None:
    """X3 모듈 전역 설정을 워커 설정에 맞춘다(샘플링 · 편집 적용 · H9 · 문법 검사)."""
    x3.apply_sampling(cfg["sampling"])
    x3.EDIT_APPLY = cfg["edit_apply"]
    x3.SYNTAX_CHECK = cfg["syntax_check"] == "on"
    x3.EDIT_STRIP = cfg["edit_strip"] == "on" and cfg["edit_apply"] == "lenient"   # 11-23 H9: lenient 마지막 단계로 줄마다 앞뒤 공백 무시 한 곳 일치
    x3.H10 = cfg["h10"] == "on"   # 11-25 H12: 이미 적용된 블록 · 관대한 적용 문법 깨짐 거절 · 자기가 만든 파일 다시 쓰기
    x3.H11 = cfg["h11"] == "on"   # 11-25 H12: 편집 뒤 새로 생긴 정의 안 된 이름 · 중복 정의 경고


def reset_tree(root: Path) -> None:
    """자동 올리기: 실패한 시도의 변경을 버리고 기준 커밋 상태로 (처음부터 새로)."""
    git(root, "checkout", "-q", "--", ".")
    git(root, "clean", "-fdq")


def stats(nr: dict) -> dict:
    keys = ("model_ms", "tool_ms", "out_tok", "edit_ok", "edit_fail", "fake_calls", "bad_json", "tool_errors", "forced_turns", "status")
    s = {k: (round(nr[k]) if isinstance(nr.get(k), float) else nr.get(k)) for k in keys}
    s["model_calls"] = len(nr["turns"])
    s["max_in"] = max((t.get("prompt_tokens") or 0 for t in nr["turns"]), default=0)
    return s


# ── 본체 ──────────────────────────────────────────────────────────────────
class Busy(RuntimeError):
    pass


def _lock():
    WORK.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        info = LOCK.read_text(encoding="utf-8", errors="replace") if LOCK.exists() else ""
        pid = int(info.split()[0]) if info.split() and info.split()[0].isdigit() else None
        alive = pid is not None and subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True,
                                                   text=True).stdout.find(str(pid)) >= 0
        if alive:
            raise Busy(f"다른 작업이 돌고 있다 ({info.strip()})")
        LOCK.unlink(missing_ok=True)
        fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.write(fd, f"{os.getpid()} {time.strftime('%Y-%m-%d %H:%M:%S')}".encode())
    os.close(fd)


def _delegate(task: str, repo: str, ref: str | None = None, files: list[str] | None = None, test_cmd: str | None = None,
              max_steps: int | None = None, repair: bool | None = None, keep_worktree: bool = True, chat=None, counter=None,
              effort: str | None = None, cfg_override: dict | None = None) -> dict:
    cfg = load_cfg(cfg_override)
    key = api_key()
    files = files or []
    effort = effort or cfg.get("effort")
    if effort is not None and effort not in x3.EFFORT_LEVELS:
        return {"status": "error", "error": f"effort 는 {', '.join(x3.EFFORT_LEVELS)} 중 하나 ({effort!r})"}
    ctx = None
    if chat is None:
        base, why = find_server(key)
        if not base:
            return {"status": "server_down", "error": f"STRATA 서버에 닿지 않는다 ({why}). 본체에서 "
                    f"`powershell -File C:\\strata-lab\\scripts\\serve-ctx.ps1 -Context {cfg['ctx']}` 로 띄운다."}
        bench = measuring()
        if bench:
            return {"status": "busy", "error": f"측정 체인이 돌고 있어 워커를 쓰지 않는다(측정값이 흔들림): {bench}"}
        ctx = server_ctx(base)
    else:
        base = "http://fake"
    apply_harness(cfg)
    try:
        _lock()
    except Busy as ex:
        return {"status": "busy", "error": str(ex)}
    wid = time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
    t_wall = time.perf_counter()
    rec = {"worker_id": wid, "repo": repo, "ref": ref, "task": task, "files": files, "test_cmd": test_cmd, "cfg": cfg, "attempts": []}
    try:
        root, base_commit, kind = make_tree(repo, ref, wid)
        rec.update(base_commit=base_commit, tree_kind=kind)
        name = Path(repo.rstrip("/\\")).name.removesuffix(".git")
        code_tools = cfg["code_tools"] == "on"
        targets = si.parse_targets(task)
        preload = (preload_block(str(root), base_commit, targets, int(cfg["preload_max_tokens"]))
                   if cfg["preload_targets"] == "on" else "")
        rec.update(targets=targets, preload_chars=len(preload))
        tw = test_write_files(task, files, targets) if cfg.get("run_tests_mode") == "tests-only" else None   # H13a
        rec.update(run_tests=tw)
        msgs = build_msgs(name, task, files, test_cmd, code_tools=code_tools, preload=preload, run_tests=tw is not None)
        ladder = effort_ladder(effort, cfg, test_cmd, repair)
        escalate = cfg["retry"] == "escalate" and effort is not None
        rec.update(effort=effort, ladder=ladder, server_ctx=ctx)
        test = None
        for n, lvl in enumerate(ladder):
            if n and escalate:   # 자동 올리기: 실패한 시도는 버리고 한 단계 높은 노력치로 처음부터
                reset_tree(root)
                msgs = build_msgs(name, task, files, test_cmd, code_tools=code_tools, preload=preload, run_tests=tw is not None)
            a = loop_args(cfg, base, max_steps, ctx, lvl)
            if tw is not None:   # H13a: 테스트 작성 티켓 - 쓴 테스트를 원본에서 돌려 볼 수 있게
                a.run_tests_fn = x3.make_run_tests(tw["default"], tw["own"], test_dirs=TEST_DIRS_W,
                                                   pythonpath=lambda r: os.pathsep.join([str(r / "src"), str(r)]))
            x3.CREATED_FILES.clear()   # H10 c: 시도마다
            nr = x3.navigate_loop(root, msgs, a, key, deny=(), chat=chat, counter=counter)
            read = x3.nav_read_ok(nr["tool_log"])
            applied, errs, fmt = x3.nav_apply_final(root, nr, sorted(p for p in read if p), ())
            att = {"n": n + 1, "effort": lvl, "force_at": a.force_at, "max_steps": a.max_steps, "ctx": a.ctx,
                   "stats": stats(nr), "applied": applied, "apply_errors": errs, "format": fmt,
                   "final": nr["final"][-2000:], "turns": nr["turns"], "tool_log": nr["tool_log"]}
            if test_cmd:
                test = run_tests(root, test_cmd, cfg["test_timeout"])
                att["test"] = {k: v for k, v in test.items() if k != "_full"}
            rec["attempts"].append(att)
            if not test_cmd or test["passed"] or n + 1 >= len(ladder) or nr["status"] != "ok":
                break
            if not escalate:
                cur, _ = diff_of(root)
                msgs = build_msgs(name, task, files, test_cmd, code_tools=code_tools, preload=preload, run_tests=tw is not None, extra=(
                    "### 이전 시도\n이미 아래 변경이 작업 트리에 적용돼 있다. 테스트가 실패했다. 한 번만 더 고칠 기회가 있다.\n\n"
                    f"```diff\n{cur[-6000:]}\n```\n\n테스트 출력 끝부분:\n```\n{test['tail']}\n```"))
        diff, stat = diff_of(root)
        last = rec["attempts"][-1]
        status = ("error" if last["stats"]["status"] != "ok" else "no_change" if not diff.strip()
                  else "tests_failed" if test and not test["passed"] else "done")
        out = {"status": status, "worker_id": wid, "base_commit": base_commit, "diff_stat": stat,
               "diff": diff if len(diff) <= DIFF_LIMIT else diff[:DIFF_LIMIT] + "\n... (잘림, 전체는 log 의 diff)",
               "tests": last.get("test"), "attempts": len(rec["attempts"]), "summary": last["final"][-1500:],
               "effort": last["effort"], "efforts_tried": [x["effort"] for x in rec["attempts"]],
               "stats": {"wall_s": round(time.perf_counter() - t_wall), **last["stats"]},
               "worktree": str(root), "log": str(LOGS / f"{wid}.json"),
               "apply_hint": "지휘자 쪽에서 diff 를 검토한 뒤 `git apply` 로 반영한다 (base_commit 기준)."}
        if cfg["scope_check"] == "on" and diff.strip():
            sc = scope_of(root, base_commit, targets)
            rec["scope"] = sc
            if sc["warnings"]:
                out["scope_warnings"] = sc["warnings"]   # 지휘자가 diff 에서 먼저 볼 곳
        rec.update(result={k: v for k, v in out.items() if k != "diff"}, diff=diff)
        if not keep_worktree:
            out["worktree"] = drop_tree(wid)
        return out
    except Exception as ex:  # noqa: BLE001
        rec["error"] = repr(ex)
        return {"status": "error", "worker_id": wid, "error": str(ex)[:800]}
    finally:
        LOGS.mkdir(parents=True, exist_ok=True)
        (LOGS / f"{wid}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
        LOCK.unlink(missing_ok=True)


# ── 위임 전 확인 · 지휘자 넘기기 (11-24 A안, docs/delegation-20261124.md) ──────────────
# 쪼개기와 '로컬에 줄지' 판단은 지휘자(클라우드 모델)가 한다. 여기서는 기계로 확인할 수 있는 것만 막거나 경고하고,
# 끝난 뒤 실패면 지휘자가 이어받도록 안내(handoff)를 붙인다. 막힌 티켓도 force=True 로 넘길 수 있다(기록에 남김).
PRE_MAX_FILES = 3             # X3 · Y 과제 크기(필수 읽기 1~3개)
PRE_CTX_SHARE = 0.5           # 먼저 볼 파일 합계(토큰 추정 = 바이트/3)가 문맥의 이 비율을 넘으면 거절
PRE_SHORT_TASK = 20           # 이보다 짧은 작업 설명은 경고
CONDUCTOR_WORDS = ("설계", "조사", "원인을 찾", "원인 분석", "전체 리팩터", "아키텍처", "마이그레이션",
                   "design", "investigate", "root cause", "architecture", "migrate")
TEST_DIRS_W = ("tests", "test", "testing")


def is_test_path(f: str) -> bool:
    return Path(f).parts[0] in ("tests", "test") if Path(f).parts else False


def is_test_write(task: str, files: list[str], new_files: set) -> bool:
    """테스트 작성 티켓인가 (위임 전 확인과 H13a 가 같은 판정을 쓴다)."""
    impl_new = any(not is_test_path(f) for f in new_files)       # R1: 구현 새 파일이 첫 줄에 있으면 테스트 작성 일이 아니다
    return bool(TESTWRITE_RE.search(task or "") or (files and all(is_test_path(f) for f in files) and not impl_new))


def test_write_files(task: str, files: list[str], targets: dict | None) -> dict | None:
    """H13a: 테스트 작성 티켓이면 {'own': 쓸 테스트 파일, 'default': 인자 없이 돌릴 다른 테스트 파일}, 아니면 None."""
    new_files = set(targets["new_files"]) if targets else set()
    if not is_test_write(task, files, new_files):
        return None
    cands = [f for f in [*sorted(new_files), *files] if is_test_path(f) and f.endswith(".py")]
    own = cands[0] if cands else None
    return {"own": own, "default": [f for f in dict.fromkeys(cands) if f != own]}


TESTWRITE_RE = re.compile(r"테스트\S*\s*(를|을)?\s*(새로\s*)?(작성|추가|써|만들)|write\s+(a\s+|the\s+)?tests?|add\s+tests?", re.I)
HANDOFF_NEXT = {
    "rejected": "티켓을 고쳐(reasons 참고) 다시 맡기거나, 위임 기준 밖이면 지휘자가 직접 한다.",
    "tests_failed": "지휘자가 이어받는다. diff 는 출발점으로만 쓰고 tests.tail 부터 본다. 같은 티켓을 그대로 다시 맡기지 않는다.",
    "no_change": "모델이 수정하지 못했다. 티켓을 더 좁혀(함수 · 기대 동작 · 경계 조건) 한 번만 다시 맡기거나 지휘자가 직접 한다.",
    "busy": "측정 체인이나 다른 작업이 돌고 있다. 기다리거나 지휘자가 직접 한다.",
    "server_down": "STRATA 서버가 꺼져 있다. 지휘자가 직접 하거나 서버를 띄운 뒤 다시 맡긴다.",
    "error": "워커 오류다. 지휘자가 직접 한다(log 확인).",
}


def precheck(task: str, repo: str, ref: str | None, files: list[str], test_cmd: str | None, cfg: dict) -> dict:
    """{'blocks': [...], 'warnings': [...], 'unchecked': [...]}. blocks 가 있으면 delegate 가 rejected 로 돌려준다(force 로 무시 가능).
    unchecked = 검사하지 못한 것(첫 줄 없음 · 원격 저장소 등). 경고와 따로 둔다 — 통과가 아니라 '모름'이다.
    12-03: files(먼저 읽을 파일)와 첫 줄(변경 의도)을 si.parse_ticket 으로 함께 읽는다. files 가 비어도 첫 줄의 기존 대상은
    같은 기준 커밋에서 존재 · 크기를 본다('새 파일:' 칸은 예외). 대상 함수는 파일 안에서 후보가 하나일 때만 확정한다."""
    blocks, warns, unchecked = [], [], []
    t = (task or "").strip()
    tk = si.parse_ticket(t, files)
    targets = tk["targets"]                             # 12-02: 티켓 첫 줄 '대상: …'
    new_files = set(targets["new_files"]) if targets else set()
    if tk["first_line"] == "none":
        unchecked.append("첫 줄(대상:)이 없어 대상 파일 · 함수 · 변경 범위를 검사하지 않는다")
    if tk["issues"]:
        warns.append("첫 줄을 다 읽지 못했다: " + "; ".join(tk["issues"]))
    warns += tk["relation"]
    if len(files) > PRE_MAX_FILES:
        blocks.append(f"먼저 볼 파일이 {len(files)}개다(기준 {PRE_MAX_FILES}개 이하). 티켓을 나눈다")
    src = Path(repo)
    local = not re.match(r"^(https?://|git@|ssh://)", repo) and (src / ".git").exists()
    read_set = set(tk["read_files"])
    target_ids: list[str] = []                         # 첫 줄 함수 중 기준 커밋에서 하나로 정해진 것
    if tk["check_files"] and not local:
        unchecked.append("로컬 git 저장소가 아니라(원격 URL 등) 파일 존재 · 크기 · 대상 함수를 검사하지 않았다")
    if tk["check_files"] and local:
        rf = ref or "HEAD"
        total, narrowed = 0, []
        for fp in tk["check_files"]:
            orig = next((f for f in files if si.norm_path(f) == fp), fp)
            body = si.read_src(src, fp, rf)
            if body is None:
                blocks.append(f"기준 커밋({rf})에 없는 파일: {orig}" if fp in read_set else
                              f"기준 커밋({rf})에 없는 대상 파일(첫 줄): {fp}. 새로 만들 파일이면 '새 파일:' 칸에 적는다")
                continue
            whole = len(body.encode("utf-8"))
            syms = [n for p, n in (targets["symbols"] if targets else []) if p == fp]
            if syms:                                    # 대상 함수가 적혀 있으면 그 범위만 센다(파일 전체 대신)
                nodes = {"nodes": si.index_source(fp, body)[0]}
                if nodes["nodes"][0].get("error"):
                    warns.append(f"{fp} 를 파싱하지 못해 대상 함수를 확인하지 못했다({nodes['nodes'][0]['error']})")
                    total += whole
                    continue
                res = [si.resolve_in_file(nodes, fp, n) for n in syms]
                target_ids += [r["id"] for r in res if r["status"] == "resolved"]
                miss = [n for n, r in zip(syms, res) if r["status"] == "missing"]
                amb = [(n, r["candidates"]) for n, r in zip(syms, res) if r["status"] == "ambiguous"]
                if miss:
                    warns.append(f"첫 줄의 함수가 기준 커밋의 {fp} 에 없다: {', '.join(miss)} (새로 만드는 거면 무시)")
                for n, c in amb:
                    warns.append(f"첫 줄의 함수 '{n}' 가 {fp} 에서 여럿이다: {', '.join(x.split('::', 1)[1] for x in c)}. "
                                 "클래스.함수로 적는다(크기는 파일 전체로 셈)")
                byid = {x["id"]: x for x in nodes["nodes"]}
                found = [byid[r["id"]] for r in res if r["status"] == "resolved"]
                if found and not miss and not amb:
                    part = int(si.span_tokens(body, [(x["start"], x["end"]) for x in found]) * 3)
                    if part < whole:
                        narrowed.append((fp, whole // 3, part // 3))
                        whole = part
            total += whole
        est = total // 3
        if est > cfg["ctx"] * PRE_CTX_SHARE:
            blocks.append(f"먼저 볼 파일 합계 약 {est:,} 토큰 - 문맥 {cfg['ctx']:,} 의 {PRE_CTX_SHARE:.0%} 를 넘는다. 범위를 줄인다")
        for fp, w_tok, p_tok in narrowed:
            if w_tok > cfg["ctx"] * PRE_CTX_SHARE:
                warns.append(f"{fp} 는 약 {w_tok:,} 토큰이라 크다. 대상 함수 범위(약 {p_tok:,} 토큰)로 통과시켰다. "
                             "파일을 넘겨 읽다 문맥 한도에 닿을 수 있으니 결과를 본다")
    if len(t) < PRE_SHORT_TASK:
        warns.append(f"작업 설명이 짧다({len(t)}자). 바꿀 함수 · 기대 동작 · 경계 조건을 적으면 통과율이 오른다")
    if not test_cmd:
        hint = ""
        if targets and targets["symbols"] and local:
            try:
                rows = [x for i in target_ids for x in si.query(src, ref or "HEAD", "tests", i)
                        if x != "(없음)" and not x.startswith("(판정 보류)")]
                sure = sorted({x for x in rows if not x.startswith("후보 ")})
                maybe = sorted({x[3:] for x in rows if x.startswith("후보 ")} - set(sure))
                if sure or maybe:   # 호출 관계일 뿐 검증 · 커버리지가 아니다
                    hint = (f". 대상 함수를 부르는 테스트(호출 관계): {', '.join(sure[:5]) or '없음'}"
                            + (f" · 이름만 같은 후보: {', '.join(maybe[:3])}" if maybe else ""))
            except Exception:  # noqa: BLE001
                hint = ""
        warns.append("test_cmd 가 없어 결과를 자동 확인하지 못한다. 지휘자가 diff 를 직접 검토한다" + hint)
    if is_test_write(t, files, new_files):
        warns.append("테스트 작성 작업이다. " + ("run_tests 도구를 준다(H13a: T 27/30, Y3 3/5). 쓴 테스트는 원본 동작을 그대로 굳히므로, "
                     "원본이 맞는지 · 빠진 경우가 없는지 지휘자가 본다" if cfg.get("run_tests_mode") == "tests-only"
                     else "측정상 약하다(y9 의 y3 0/5, import 오류). 지휘자가 하거나 결과를 꼼꼼히 본다"))
    hit = [k for k in CONDUCTOR_WORDS if k.lower() in t.lower()]
    if hit:
        warns.append(f"지휘자 쪽 일로 보이는 말이 있다({', '.join(hit)}). 설계 · 조사 · 큰 리팩터링은 맡기지 않는다")
    return {"blocks": blocks, "warnings": warns, "unchecked": unchecked}


def handoff(status: str) -> dict | None:
    """done 이 아니면 지휘자가 이어받을 안내."""
    if status == "done":
        return None
    return {"to": "conductor", "next": HANDOFF_NEXT.get(status, HANDOFF_NEXT["error"]),
            "retry_limit": "같은 작업은 티켓을 고쳐 최대 1번만 다시 맡긴다. 두 번 실패하면 지휘자가 한다"}


def _log_route(rec: dict) -> None:
    """위임 판단 기록(실사용 시연 · 기준 점검용). work/worker/logs/route.jsonl, git 제외."""
    try:
        LOGS.mkdir(parents=True, exist_ok=True)
        with open(LOGS / "route.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"ts": time.strftime("%Y-%m-%d %H:%M:%S"), **rec}, ensure_ascii=False) + "\n")
    except OSError:
        pass


def delegate(task: str, repo: str, ref: str | None = None, files: list[str] | None = None, test_cmd: str | None = None,
             max_steps: int | None = None, repair: bool | None = None, keep_worktree: bool = True, chat=None, counter=None,
             effort: str | None = None, cfg_override: dict | None = None, force: bool = False) -> dict:
    """위임 전 확인 → _delegate → done 이 아니면 handoff. 반환 status 에 rejected 가 더해진다."""
    pre = precheck(task, repo, ref, files or [], test_cmd, load_cfg(cfg_override))
    if pre["blocks"] and not force:
        r = {"status": "rejected", "reasons": pre["blocks"]}
    else:
        r = _delegate(task, repo, ref, files, test_cmd, max_steps, repair, keep_worktree, chat, counter, effort, cfg_override)
        if pre["blocks"]:
            r["forced_past"] = pre["blocks"]
    if pre["warnings"]:
        r["warnings"] = pre["warnings"]
    if pre["unchecked"]:
        r["unchecked"] = pre["unchecked"]   # 12-03: 검사하지 못한 것(통과 아님)
    h = handoff(r["status"])
    if h:
        r["handoff"] = h
    _log_route({"status": r["status"], "worker_id": r.get("worker_id"), "repo": repo, "files": len(files or []),
                "test_cmd": bool(test_cmd), "blocks": pre["blocks"], "warnings": pre["warnings"], "unchecked": pre["unchecked"], "force": force,
                "fake": chat is not None})
    return r


def status() -> dict:
    cfg = load_cfg()
    base, why = find_server(api_key())
    return {"server": base or f"down ({why})", "busy": LOCK.read_text(encoding="utf-8") if LOCK.exists() else None,
            "measuring": measuring(),
            "cfg": cfg, "worktrees": sorted(p.name for p in WORK.iterdir() if p.is_dir() and p.name != "logs") if WORK.exists() else []}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--drop", metavar="WORKER_ID")
    ap.add_argument("--repo")
    ap.add_argument("--ref")
    ap.add_argument("--task")
    ap.add_argument("--task-file")
    ap.add_argument("--files", nargs="*")
    ap.add_argument("--test-cmd")
    ap.add_argument("--max-steps", type=int)
    ap.add_argument("--effort", choices=list(x3.EFFORT_LEVELS), help="노력치 (기본: configs/worker.json 의 effort)")
    ap.add_argument("--no-repair", action="store_true", help="테스트가 실패해도 다시 시도하지 않음")
    ap.add_argument("--diff-only", action="store_true", help="diff 만 표준 출력으로 (나머지는 표준 오류)")
    ap.add_argument("--force", action="store_true", help="위임 전 확인(precheck)에서 막혀도 진행")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if a.status:
        print(json.dumps(status(), ensure_ascii=False, indent=1))
        return 0
    if a.drop:
        print(drop_tree(a.drop))
        return 0
    task = Path(a.task_file).read_text(encoding="utf-8") if a.task_file else a.task
    if not (a.repo and task):
        ap.error("--repo 와 --task(또는 --task-file)가 필요하다")
    r = delegate(task, a.repo, a.ref, a.files, a.test_cmd, a.max_steps, False if a.no_repair else None, effort=a.effort, force=a.force)
    if a.diff_only:
        print(json.dumps({k: v for k, v in r.items() if k != "diff"}, ensure_ascii=False, indent=1), file=sys.stderr)
        print(r.get("diff", ""), end="")
    else:
        print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0 if r["status"] in ("done", "no_change") else 1


if __name__ == "__main__":
    raise SystemExit(main())
