"""경량 코드 색인 — Python 저장소의 모듈 · 클래스 · 함수와 관계(contains · calls · imports · verifies)를 표준 라이브러리 ast 로 만든다.

모델에게 새 도구로 주지 않는다(T2 outline · read_symbol 은 17/30 vs 21/30 으로 기각). 쓰는 곳은 하네스와 지휘자다.
  - 위임 전 확인: 티켓 첫 줄의 대상 함수가 기준 커밋에 있는지, 함수 범위 크기(파일 전체 대신)
  - 위임 뒤 범위 검사: 첫 줄에 없는 파일 · 새 정의, 이미 같은 이름이 있는 새 함수(중복 도우미)
  - 지휘자 조회: 파일 전체를 읽지 않고 개요 · 위치 · 호출하는 곳 · 대상 함수를 부르는 테스트를 본다
구조는 codegraph-rust(nodes · edges, 결정적 색인)와 MCP server-memory(entity · relation)를 참고했다. 저장소가 작아 DB 없이 매번 만든다.

    python scripts/worker/symbol_index.py --repo C:\\strata-lab outline scripts/worker/batch.py
    python scripts/worker/symbol_index.py --repo C:\\strata-lab find precheck
    python scripts/worker/symbol_index.py --repo C:\\strata-lab callers error_type_of
    python scripts/worker/symbol_index.py --repo C:\\strata-lab tests precheck
    python scripts/worker/symbol_index.py --repo C:\\strata-lab --ref HEAD~3 stats
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
import warnings
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", ".mypy_cache", ".pytest_cache", "dist", "build", ".tox"}
CHARS_PER_TOKEN = 3.0          # run_x3 PAGE 와 같은 추정
COMMON_NAMES = {"main", "run", "setup", "setUp", "tearDown", "wrapped", "inner", "helper", "_inner"}


# ── 원본 읽기 (작업 트리 또는 git 기준 커밋) ─────────────────────────────────────
def _git(repo: str | Path, *a: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise RuntimeError(f"git {' '.join(a)}: {r.stderr.strip()[:300]}")
    return r.stdout


def list_py(repo: str | Path, ref: str | None) -> list[str]:
    if ref:
        names = _git(repo, "ls-tree", "-r", "--name-only", ref).splitlines()
    elif (Path(repo) / ".git").exists():
        # 작업 트리: 추적 파일 + .gitignore 밖의 새 파일만 (work/ · 실험 산출물을 걷지 않는다. 12-02 전체 걷기 33초)
        names = _git(repo, "ls-files", "-co", "--exclude-standard").splitlines()
    else:
        root = Path(repo)
        names = [p.relative_to(root).as_posix() for p in root.rglob("*.py")]
    return sorted(n for n in names if n.endswith(".py") and not (set(n.split("/")[:-1]) & SKIP_DIRS))


def read_many(repo: str | Path, ref: str | None, paths: list[str]) -> dict[str, str | None]:
    """여러 파일을 한 번에. ref 가 있으면 `git cat-file --batch` 프로세스 하나로 읽는다(파일마다 git show 하면 75개에 2초)."""
    if not ref:
        return {p: read_src(repo, p, None) for p in paths}
    r = subprocess.run(["git", "-C", str(repo), "cat-file", "--batch"], capture_output=True,
                       input="".join(f"{ref}:{p}\n" for p in paths).encode("utf-8"))
    out, buf, i = {}, r.stdout, 0
    for p in paths:
        nl = buf.index(b"\n", i)
        head = buf[i:nl].split()
        i = nl + 1
        if len(head) == 3 and head[1] == b"blob":
            size = int(head[2])
            out[p] = buf[i:i + size].decode("utf-8", "replace")
            i += size + 1
        else:
            out[p] = None                         # missing · 트리 등
    return out


def read_src(repo: str | Path, path: str, ref: str | None) -> str | None:
    if ref:
        r = subprocess.run(["git", "-C", str(repo), "show", f"{ref}:{path}"], capture_output=True)
        return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else None
    p = Path(repo) / path
    return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else None


# ── 한 파일 색인 ──────────────────────────────────────────────────────────────
def _sig(node: ast.AST) -> str:
    if isinstance(node, ast.ClassDef):
        bases = ", ".join(ast.unparse(b) for b in node.bases)
        return f"class {node.name}({bases})" if bases else f"class {node.name}"
    pre = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
    return f"{pre} {node.name}({ast.unparse(node.args)})"


def _calls(node: ast.AST) -> list[str]:
    out = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Call):
            f = n.func
            if isinstance(f, ast.Name):
                out.add(f.id)
            elif isinstance(f, ast.Attribute):
                out.add(f.attr)
    return sorted(out)


def _is_test(path: str, name: str) -> bool:
    parts = path.split("/")
    return name.startswith("test") and (parts[0] in ("tests", "test") or parts[-1].startswith("test_"))


def index_source(path: str, src: str) -> tuple[list[dict], list[dict]]:
    """(nodes, edges). 모듈 수준 함수 · 클래스 · 메서드만 노드로 둔다(안쪽 함수는 바깥 함수의 일부)."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")      # 남의 코드의 잘못된 이스케이프 경고(SyntaxWarning)를 출력에 섞지 않는다
            tree = ast.parse(src)
    except SyntaxError as ex:
        return [{"id": path, "kind": "module", "path": path, "error": f"SyntaxError {ex.lineno}"}], []
    lines = src.count("\n") + 1
    nodes = [{"id": path, "kind": "module", "path": path, "start": 1, "end": lines}]
    edges = []
    for n in tree.body:
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            mods = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module or "."]
            edges += [{"from": path, "to": m, "kind": "imports"} for m in mods]

    def add(n: ast.AST, qual: str, parent: str, kind: str):
        nid = f"{path}::{qual}"
        nodes.append({"id": nid, "kind": kind, "path": path, "name": n.name, "qual": qual,
                      "start": min([d.lineno for d in getattr(n, "decorator_list", [])] + [n.lineno]),
                      "end": n.end_lineno, "sig": _sig(n)})
        edges.append({"from": parent, "to": nid, "kind": "contains"})
        if kind != "class":
            edges.extend({"from": nid, "to": c, "kind": "calls"} for c in _calls(n))
        return nid

    for n in tree.body:
        if isinstance(n, ast.ClassDef):
            cid = add(n, n.name, path, "class")
            for m in n.body:
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    add(m, f"{n.name}.{m.name}", cid, "test" if _is_test(path, m.name) else "method")
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            add(n, n.name, path, "test" if _is_test(path, n.name) else "function")
    return nodes, edges


def build(repo: str | Path, ref: str | None = None, paths: list[str] | None = None) -> dict:
    """{'nodes': [...], 'edges': [...]} + verifies(테스트 → 부르는 이름이 같은 저장소 함수). ref 가 있으면 그 커밋 기준."""
    nodes, edges = [], []
    plist = paths if paths is not None else list_py(repo, ref)
    for p, src in read_many(repo, ref, plist).items():
        if src is not None:
            a, b = index_source(p, src)
            nodes += a
            edges += b
    by_name: dict[str, list[str]] = {}
    for n in nodes:
        if n["kind"] in ("function", "method", "class"):
            by_name.setdefault(n["name"], []).append(n["id"])
    for e in [e for e in edges if e["kind"] == "calls"]:
        if e["from"].split("::", 1)[-1].split(".")[-1].startswith("test"):
            edges += [{"from": e["from"], "to": t, "kind": "verifies"} for t in by_name.get(e["to"], [])]
    return {"repo": str(repo), "ref": ref, "nodes": nodes, "edges": edges}


def symbols(idx: dict) -> list[dict]:
    return [n for n in idx["nodes"] if n["kind"] != "module"]


# ── 티켓 첫 줄 (docs/delegation-20261124.md 2절) ─────────────────────────────────
PATH_RE = re.compile(r"[\w.\-/\\]+\.\w+")


def parse_targets(task: str) -> dict | None:
    """'대상: a.py · f(), g()[, 새 파일: b.py]' → {'files', 'symbols': [(path, name)], 'new_files'}. 첫 줄이 아니면 None."""
    first = (task or "").strip().splitlines()[0] if (task or "").strip() else ""
    m = re.match(r"^\s*(대상|target)\s*[:：]\s*(.+)$", first, re.I)
    if not m:
        return None
    out = {"files": [], "symbols": [], "new_files": []}
    cur = None
    for seg in [s.strip() for s in m.group(2).strip().strip("[]").split(",")]:
        seg = seg.strip("[] ")
        if not seg:
            continue
        nm = re.match(r"^(새\s*파일|new\s*file)\s*[:：]\s*(.+)$", seg, re.I)
        if nm:
            out["new_files"] += [p.replace("\\", "/") for p in PATH_RE.findall(nm.group(2))]
            continue
        head, dot, tail = seg.partition("·")
        if dot or (PATH_RE.fullmatch(seg) and not seg.endswith("()")):
            cur = head.strip().replace("\\", "/")
            if cur not in out["files"]:
                out["files"].append(cur)
            names = tail if dot else ""
        else:
            names = seg            # 앞 파일의 함수를 쉼표로 이어 적은 경우: 'a.py · f(), g()'
        for nm2 in [x.strip().removesuffix("()").strip() for x in names.split("·") if x.strip()]:
            if cur and re.fullmatch(r"[A-Za-z_][\w.]*", nm2):
                out["symbols"].append((cur, nm2))
    return out


def find_symbol(idx: dict, path: str, name: str) -> dict | None:
    for n in symbols(idx):
        if n["path"] == path and (n["qual"] == name or n["name"] == name):
            return n
    return None


def span_tokens(src: str, spans: list[tuple[int, int]]) -> int:
    lines = src.splitlines()
    return int(sum(len("\n".join(lines[s - 1:e])) for s, e in spans) / CHARS_PER_TOKEN)


def numbered(src: str, start: int, end: int) -> str:
    lines = src.splitlines()
    return "\n".join(f"{i:>5}| {lines[i - 1]}" for i in range(start, min(end, len(lines)) + 1))


# ── 위임 뒤 범위 검사 ─────────────────────────────────────────────────────────
def specific(name: str) -> bool:
    """중복 도우미로 볼 만큼 구체적인 이름인가. load · run 같은 짧은 일반 이름은 서로 다른 일을 해도 겹친다
    (12-02 재현: route_summary.py::load ↔ reports/figures/plots.py::load 오탐 1건)."""
    core = name.strip("_")
    return "_" in core or len(core) >= 8


def _quals(src: str | None) -> set[str]:
    if src is None:
        return set()
    return {n["qual"] for n in index_source("x", src)[0] if n["kind"] != "module" and "qual" in n}


def scope_check(repo: str | Path, base: str, after_root: str | Path, changed: list[tuple[str, str]],
                targets: dict | None, base_idx: dict | None = None) -> dict:
    """changed = [(상태 A/M/D, 경로)]. 반환 {'warnings': [...], 'new_symbols': [...], 'out_of_scope': [...]}.
    targets 가 없으면 범위 검사는 하지 않고 중복 이름만 본다."""
    warns, new_syms, oos = [], [], []
    allowed = set(targets["files"] + targets["new_files"]) if targets else None
    tsyms = {(p, n.split(".")[-1]) for p, n in targets["symbols"]} if targets else set()
    if base_idx is None:
        base_idx = build(repo, base)
    existing: dict[str, list[str]] = {}
    for n in symbols(base_idx):
        existing.setdefault(n["name"], []).append(n["id"])
    for st, path in changed:
        path = path.replace("\\", "/")
        if allowed is not None and path not in allowed:
            oos.append(path)
            warns.append(f"첫 줄에 없는 파일을 {'만들었다' if st == 'A' else '고쳤다'}: {path}")
        if not path.endswith(".py") or st == "D":
            continue
        p = Path(after_root) / path
        after = p.read_text(encoding="utf-8", errors="replace") if p.is_file() else None
        added = sorted(_quals(after) - _quals(read_src(repo, path, base) if st != "A" else None))
        for q in added:
            name = q.split(".")[-1]
            new_syms.append(f"{path}::{q}")
            if targets is not None and (path, name) not in tsyms and not _is_test(path, name):
                warns.append(f"첫 줄에 없는 새 정의: {path}::{q}")
            if name.startswith("__") or name in COMMON_NAMES or _is_test(path, name) or not specific(name):
                continue
            dup = [i for i in existing.get(name, []) if not i.startswith(path + "::")]
            if dup:
                warns.append(f"같은 이름이 이미 있다(중복 도우미?): {path}::{q} ↔ {', '.join(dup[:3])}")
    return {"warnings": warns, "new_symbols": new_syms, "out_of_scope": oos}


# ── 지휘자 조회 CLI ───────────────────────────────────────────────────────────
def _fmt(n: dict) -> str:
    return f"{n['path']}:{n['start']}-{n['end']}  {n.get('sig', n['kind'])}"


QUERIES = ("outline", "find", "callers", "tests", "stats")


def query(repo: str | Path, ref: str | None, cmd: str, arg: str | None = None) -> list[str]:
    """지휘자 조회 결과 줄들. outline(파일) · find · callers · tests(이름) · stats."""
    if cmd == "outline":
        if not arg:
            raise ValueError("outline 에는 파일 경로가 필요하다")
        idx = build(repo, ref, [arg.replace("\\", "/")])
        if not idx["nodes"]:
            return [f"(없는 파일: {arg})"]
        imps = sorted({e["to"] for e in idx["edges"] if e["kind"] == "imports"})
        head = f"# {arg}  ({idx['nodes'][0].get('end', '?')}줄)  imports: {', '.join(imps)}"
        return [head] + [("    " if "." in n["qual"] else "") + f"{n['start']}-{n['end']}  {n['sig']}" for n in symbols(idx)]
    idx = build(repo, ref)
    if cmd == "stats":
        kinds: dict[str, int] = {}
        for x in idx["nodes"] + idx["edges"]:
            kinds[x["kind"]] = kinds.get(x["kind"], 0) + 1
        return [json.dumps(kinds, ensure_ascii=False)]
    if cmd not in QUERIES:
        raise ValueError(f"알 수 없는 조회 {cmd}")
    if not arg:
        raise ValueError(f"{cmd} 에는 이름이 필요하다")
    hits = [n for n in symbols(idx) if arg in (n["name"], n["qual"])]
    ids = {n["id"] for n in hits}
    byid = {n["id"]: n for n in idx["nodes"]}
    if cmd == "find":
        rows = [_fmt(n) for n in hits]
    elif cmd == "callers":
        rows = [_fmt(byid[e["from"]]) for e in idx["edges"] if e["kind"] == "calls" and e["to"] == arg and e["from"] in byid]
    else:
        rows = sorted({byid[e["from"]]["path"] + "::" + byid[e["from"]]["qual"].replace(".", "::")
                       for e in idx["edges"] if e["kind"] == "verifies" and e["to"] in ids and e["from"] in byid})
    return rows or ["(없음)"]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="경량 코드 색인 조회 (지휘자용)")
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parents[2]))
    ap.add_argument("--ref", help="git 기준 커밋 (없으면 작업 트리)")
    ap.add_argument("cmd", choices=[*QUERIES, "json"])
    ap.add_argument("arg", nargs="?")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    if a.cmd == "json":
        print(json.dumps(build(a.repo, a.ref), ensure_ascii=False))
        return 0
    try:
        print("\n".join(query(a.repo, a.ref, a.cmd, a.arg)))
    except ValueError as ex:
        ap.error(str(ex))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
