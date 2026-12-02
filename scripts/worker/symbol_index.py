"""경량 코드 색인 — Python 저장소의 모듈 · 클래스 · 함수와 관계(contains · calls · imports · test_calls)를 표준 라이브러리 ast 로 만든다.

모델에게 새 도구로 주지 않는다(T2 outline · read_symbol 은 17/30 vs 21/30 으로 기각). 쓰는 곳은 하네스와 지휘자다.
  - 위임 전 확인: 티켓 첫 줄의 대상 함수가 기준 커밋에 있는지, 함수 범위 크기(파일 전체 대신)
  - 위임 뒤 범위 검사: 첫 줄에 없는 파일 · 새 정의 · 바뀐 기존 함수 · 함수 밖 변경, 이미 같은 이름이 있는 새 함수(중복 도우미)
  - 지휘자 조회: 파일 전체를 읽지 않고 개요 · 위치 · 호출하는 곳 · 대상 함수를 부르는 테스트를 본다
구조는 codegraph-rust(nodes · edges, 결정적 색인)와 MCP server-memory(entity · relation)를 참고했다. 저장소가 작아 DB 없이 매번 만든다.

12-03 함수 ID 통일(docs/ontology-index-20261202.md 7절):
  - 기준 ID = '경로::클래스.함수'(모듈 함수는 '경로::함수'). 노드 id 와 같다. 짧은 이름은 후보가 하나일 때만 확정한다.
  - 호출 관계는 import · 같은 파일 정의 · self · 생성자 바인딩으로 수신 객체를 특정할 때만 'resolved'(확정),
    그 밖은 같은 이름 후보를 'candidate' 로만 둔다. 테스트가 함수를 부른다는 것은 검증 · 커버리지가 아니다(test_calls).

    python scripts/worker/symbol_index.py --repo C:\\strata-lab outline scripts/worker/batch.py
    python scripts/worker/symbol_index.py --repo C:\\strata-lab find precheck
    python scripts/worker/symbol_index.py --repo C:\\strata-lab resolve scripts/worker/strata_worker.py::precheck
    python scripts/worker/symbol_index.py --repo C:\\strata-lab callers tools/repo.py::error_type_of
    python scripts/worker/symbol_index.py --repo C:\\strata-lab tests precheck
    python scripts/worker/symbol_index.py --repo C:\\strata-lab --ref HEAD~3 stats
"""
from __future__ import annotations

import argparse
import ast
import difflib
import json
import re
import subprocess
import sys
import warnings
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", ".mypy_cache", ".pytest_cache", "dist", "build", ".tox"}
CHARS_PER_TOKEN = 3.0          # run_x3 PAGE 와 같은 추정
COMMON_NAMES = {"main", "run", "setup", "setUp", "tearDown", "wrapped", "inner", "helper", "_inner"}
FUNC_KINDS = ("function", "method", "test")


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


def _dotted(e: ast.AST) -> str | None:
    """Name · Attribute 사슬을 'a.b.c' 로. 그 밖(호출 결과 · 첨자 등)은 None."""
    parts = []
    while isinstance(e, ast.Attribute):
        parts.append(e.attr)
        e = e.value
    if isinstance(e, ast.Name):
        parts.append(e.id)
        return ".".join(reversed(parts))
    return None


def _callsites(fn: ast.AST, in_class: str | None) -> list[dict]:
    """함수 안의 호출 지점. 수신 객체를 AST 로 알 수 있는 만큼만 적는다(해석은 build 에서 저장소 전체를 보고 한다).
    t=name: f()   t=attr: x.f() 이고 r = self(같은 클래스) · inst(생성자로 만든 변수 · A().f()) · dotted(모듈 · 클래스 이름) · other."""
    binds: dict[str, set] = {}
    for n in ast.walk(fn):
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) \
                and isinstance(n.value, ast.Call) and _dotted(n.value.func):
            binds.setdefault(n.targets[0].id, set()).add(_dotted(n.value.func))
        elif isinstance(n, (ast.Assign, ast.AugAssign, ast.AnnAssign)):   # 다른 값으로도 바뀌는 변수는 특정하지 않는다
            for t in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                if isinstance(t, ast.Name):
                    binds.setdefault(t.id, set()).add("?")
    seen, out = set(), []
    for n in ast.walk(fn):
        if not isinstance(n, ast.Call):
            continue
        f = n.func
        if isinstance(f, ast.Name):
            s = {"t": "name", "name": f.id}
        elif isinstance(f, ast.Attribute):
            v = f.value
            if isinstance(v, ast.Name) and v.id in ("self", "cls") and in_class:
                s = {"t": "attr", "attr": f.attr, "r": "self"}
            elif isinstance(v, ast.Name) and v.id in binds:
                b = binds[v.id]
                s = ({"t": "attr", "attr": f.attr, "r": "inst", "cls": next(iter(b))} if len(b) == 1 and "?" not in b
                     else {"t": "attr", "attr": f.attr, "r": "other"})
            elif isinstance(v, ast.Call) and _dotted(v.func):
                s = {"t": "attr", "attr": f.attr, "r": "inst", "cls": _dotted(v.func)}
            elif _dotted(v):
                s = {"t": "attr", "attr": f.attr, "r": "dotted", "name": _dotted(v)}
            else:
                s = {"t": "attr", "attr": f.attr, "r": "other"}
        else:
            continue
        k = json.dumps(s, sort_keys=True)
        if k not in seen:
            seen.add(k)
            out.append(s)
    return out


def _is_test(path: str, name: str) -> bool:
    parts = path.split("/")
    return name.startswith("test") and (parts[0] in ("tests", "test") or parts[-1].startswith("test_"))


def index_source(path: str, src: str) -> tuple[list[dict], list[dict]]:
    """(nodes, edges). 모듈 수준 함수 · 클래스 · 메서드만 노드로 둔다(안쪽 함수는 바깥 함수의 일부).
    calls 엣지는 여기서는 이름(to)과 호출 지점(site)만 갖고, build 가 저장소 전체를 보고 ID 로 해석한다."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")      # 남의 코드의 잘못된 이스케이프 경고(SyntaxWarning)를 출력에 섞지 않는다
            tree = ast.parse(src)
    except SyntaxError as ex:
        return [{"id": path, "kind": "module", "path": path, "error": f"SyntaxError {ex.lineno}"}], []
    lines = src.count("\n") + 1
    imp_spans = [(n.lineno, n.end_lineno) for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
    nodes = [{"id": path, "kind": "module", "path": path, "start": 1, "end": lines, "import_spans": imp_spans}]
    edges = []
    for n in tree.body:
        if isinstance(n, ast.Import):
            for a in n.names:
                edges.append({"from": path, "to": a.name, "kind": "imports", "name": None,
                              "alias": a.asname or a.name.split(".")[0], "bind": a.name if a.asname else a.name.split(".")[0]})
        elif isinstance(n, ast.ImportFrom):
            mod = n.module or ""
            if n.level:                           # 상대 import: 파일 위치에서 경로로 바꿔 둔다
                pkg = path.split("/")[:-n.level]
                mod = ".".join(pkg + ([mod] if mod else []))
            for a in n.names:
                edges.append({"from": path, "to": n.module or ".", "kind": "imports", "name": a.name,
                              "alias": a.asname or a.name, "bind": mod, "relative": bool(n.level)})

    def add(n: ast.AST, qual: str, parent: str, kind: str, cls: str | None = None):
        nid = f"{path}::{qual}"
        nodes.append({"id": nid, "kind": kind, "path": path, "name": n.name, "qual": qual,
                      "start": min([d.lineno for d in getattr(n, "decorator_list", [])] + [n.lineno]),
                      "end": n.end_lineno, "sig": _sig(n)})
        edges.append({"from": parent, "to": nid, "kind": "contains"})
        if kind != "class":
            edges.extend({"from": nid, "to": s.get("name") or s.get("attr"), "kind": "calls", "site": s}
                         for s in _callsites(n, cls))
        return nid

    for n in tree.body:
        if isinstance(n, ast.ClassDef):
            cid = add(n, n.name, path, "class")
            for m in n.body:
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    add(m, f"{n.name}.{m.name}", cid, "test" if _is_test(path, m.name) else "method", n.name)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            add(n, n.name, path, "test" if _is_test(path, n.name) else "function")
    return nodes, edges


# ── 저장소 색인 · 호출 해석 ───────────────────────────────────────────────────
class _Resolver:
    """파일별 정의 · import 바인딩으로 호출 지점을 ID 로 바꾼다. 확정할 수 없으면 같은 이름 후보만 돌려준다."""

    def __init__(self, nodes: list[dict], edges: list[dict]):
        self.paths = sorted({n["path"] for n in nodes})
        self.top: dict[str, dict] = {p: {} for p in self.paths}        # path → {이름: id} (모듈 함수 · 클래스)
        self.methods: dict[str, dict] = {}                              # 클래스 id → {메서드 이름: id}
        self.imports: dict[str, dict] = {p: {} for p in self.paths}    # path → {별칭: import 엣지}
        self.by_name: dict[str, list[str]] = {}
        self.kind = {n["id"]: n["kind"] for n in nodes}
        for n in nodes:
            if n["kind"] == "module":
                continue
            self.by_name.setdefault(n["name"], []).append(n["id"])
            if "." not in n["qual"]:
                self.top[n["path"]][n["name"]] = n["id"]
            else:
                cls = f"{n['path']}::{n['qual'].rsplit('.', 1)[0]}"
                self.methods.setdefault(cls, {})[n["name"]] = n["id"]
        for e in edges:
            if e["kind"] == "imports" and e["from"] in self.imports:
                self.imports[e["from"]][e["alias"]] = e

    def module(self, dotted: str) -> str | None:
        """'a.b' → 저장소 안의 a/b.py 또는 a/b/__init__.py. 뒤쪽이 맞는 파일이 하나일 때만."""
        if not dotted:
            return None
        tail = dotted.replace(".", "/")
        c = [p for p in self.paths if p in (tail + ".py", tail + "/__init__.py")
             or p.endswith("/" + tail + ".py") or p.endswith("/" + tail + "/__init__.py")]
        return c[0] if len(c) == 1 else None

    def name_in(self, path: str, name: str, hop: int = 0) -> str | None:
        """path 에서 이름 name 이 가리키는 정의 id (같은 파일 정의 → from-import 한 단계)."""
        if name in self.top.get(path, {}):
            return self.top[path][name]
        imp = self.imports.get(path, {}).get(name)
        if imp and imp["name"] and hop == 0:
            mp = self.module(imp["bind"])
            if mp:
                return self.name_in(mp, imp["name"], 1)
        return None

    def dotted(self, path: str, d: str) -> tuple[str, str] | None:
        """'X' · 'X.Y' → ('class', id) 또는 ('module', 파일 경로)."""
        head, *rest = d.split(".")
        local = self.name_in(path, head) if not rest else None
        if local and self.kind.get(local) == "class":
            return ("class", local)
        imp = self.imports.get(path, {}).get(head)
        if not imp:
            return None
        if imp["name"] is None:                 # import a.b [as X]
            mp = self.module(".".join([imp["bind"], *rest]))
            if mp:
                return ("module", mp)
            if rest:                             # X.Klass
                mp = self.module(".".join([imp["bind"], *rest[:-1]]))
                cid = self.top.get(mp, {}).get(rest[-1]) if mp else None
                return ("class", cid) if cid and self.kind.get(cid) == "class" else None
            return None
        sub = self.module(".".join([imp["bind"], imp["name"], *rest]))   # from pkg import mod
        if sub:
            return ("module", sub)
        if not rest:
            cid = self.name_in(path, head)
            return ("class", cid) if cid and self.kind.get(cid) == "class" else None
        return None

    def cands(self, name: str, methods: bool) -> list[str]:
        return sorted(i for i in self.by_name.get(name, [])
                      if (self.kind[i] in ("method", "test") and "." in i.split("::", 1)[1]) == methods
                      or (not methods and self.kind[i] == "class"))

    def call(self, path: str, caller: str, s: dict) -> tuple[str, list[str]]:
        """('resolved', [id]) · ('candidate', [ids]) · ('external', [])."""
        if s["t"] == "name":
            hit = self.name_in(path, s["name"])
            if hit:
                return "resolved", [hit]
            imp = self.imports.get(path, {}).get(s["name"])
            if imp and not self.module(imp["bind"]) and not imp.get("relative"):
                return "external", []           # 저장소 밖 모듈에서 가져온 이름
            c = self.cands(s["name"], False)
            return ("candidate", c) if c else ("external", [])
        attr = s["attr"]
        if s["r"] == "self":
            cls = caller.rsplit(".", 1)[0]
            hit = self.methods.get(cls, {}).get(attr)
            if hit:
                return "resolved", [hit]
        elif s["r"] in ("inst", "dotted"):
            d = self.dotted(path, s["cls"] if s["r"] == "inst" else s["name"])
            if d and d[0] == "class":
                hit = self.methods.get(d[1], {}).get(attr)
                if hit:
                    return "resolved", [hit]
            elif d and d[0] == "module" and s["r"] == "dotted":
                hit = self.top.get(d[1], {}).get(attr)
                if hit:
                    return "resolved", [hit]
                return "external", []           # 저장소 모듈인데 그 이름이 없음(재수출 등) — 특정 못 함
            elif d is None and s["r"] == "dotted":
                imp = self.imports.get(path, {}).get(s["name"].split(".")[0])
                if imp and not imp.get("relative") and not self.module(imp["bind"]) and \
                        not (imp["name"] and self.module(f"{imp['bind']}.{imp['name']}")):
                    return "external", []       # json.load() 처럼 저장소 밖 모듈
        c = self.cands(attr, True) + self.cands(attr, False)
        return ("candidate", sorted(set(c))) if c else ("external", [])


def build(repo: str | Path, ref: str | None = None, paths: list[str] | None = None) -> dict:
    """{'nodes', 'edges'}. calls · test_calls 엣지는 to = 기준 ID, how = resolved(확정) · candidate(같은 이름 후보).
    test_calls 는 '테스트가 그 함수를 부른다'는 뜻일 뿐 검증 · 커버리지가 아니다. ref 가 있으면 그 커밋 기준."""
    nodes, raw = [], []
    plist = paths if paths is not None else list_py(repo, ref)
    for p, src in read_many(repo, ref, plist).items():
        if src is not None:
            a, b = index_source(p, src)
            nodes += a
            raw += b
    rs = _Resolver(nodes, raw)
    edges, best = [], {}
    for e in raw:
        if e["kind"] != "calls":
            edges.append(e)
            continue
        how, ids = rs.call(e["from"].split("::", 1)[0], e["from"], e["site"])
        for t in ids:
            k = (e["from"], t)
            if best.get(k) != "resolved":
                best[k] = how
    for (f, t), how in sorted(best.items()):
        edges.append({"from": f, "to": t, "kind": "calls", "how": how})
        if rs.kind.get(f) == "test":
            edges.append({"from": f, "to": t, "kind": "test_calls", "how": how})
    return {"repo": str(repo), "ref": ref, "nodes": nodes, "edges": edges}


def symbols(idx: dict) -> list[dict]:
    return [n for n in idx["nodes"] if n["kind"] != "module"]


def resolve(idx: dict, ref: str) -> dict:
    """'경로::클래스.함수' · '경로::함수' · '클래스.함수' · '함수' → {'status': resolved|ambiguous|missing, 'id', 'candidates'}.
    짧은 이름은 후보가 하나일 때만 확정한다. 테스트 출력 꼴 '경로::클래스::함수' 도 받는다."""
    r = ref.strip().removesuffix("()").replace("\\", "/")
    syms = symbols(idx)
    if "::" in r:
        path, q = r.split("::", 1)
        q = q.replace("::", ".")
        pool = [n for n in syms if n["path"] == path and n["qual"] == q] or \
               ([n for n in syms if n["path"] == path and n["name"] == q] if "." not in q else [])
    elif "." in r:
        pool = [n for n in syms if n["qual"] == r]
    else:
        pool = [n for n in syms if n["name"] == r]
    ids = sorted(n["id"] for n in pool)
    if len(ids) == 1:
        return {"status": "resolved", "id": ids[0], "candidates": ids}
    return {"status": "ambiguous" if ids else "missing", "id": None, "candidates": ids}


def resolve_in_file(idx: dict, path: str, name: str) -> dict:
    """티켓 첫 줄의 '파일 · 이름' 해석. '클래스.함수' 는 그대로, 짧은 이름은 그 파일에서 같은 이름이 하나일 때만 확정한다
    (모듈 함수 work 와 A.work 가 함께 있으면 'work' 는 보류). 반환 꼴은 resolve 와 같다."""
    name = name.strip().removesuffix("()")
    syms = [n for n in symbols(idx) if n["path"] == path]
    pool = [n for n in syms if n["qual"] == name] if "." in name else [n for n in syms if n["name"] == name]
    ids = sorted(n["id"] for n in pool)
    if len(ids) == 1:
        return {"status": "resolved", "id": ids[0], "candidates": ids}
    return {"status": "ambiguous" if ids else "missing", "id": None, "candidates": ids}


# ── 티켓 첫 줄 (docs/delegation-20261124.md 2절) ─────────────────────────────────
PATH_RE = re.compile(r"[\w.\-/\\]+\.\w+")


def _parse_first(task: str) -> tuple[dict | None, list[str]]:
    first = (task or "").strip().splitlines()[0] if (task or "").strip() else ""
    m = re.match(r"^\s*(대상|target)\s*[:：]\s*(.*)$", first, re.I)
    if not m:
        return None, []
    out, issues = {"files": [], "symbols": [], "new_files": []}, []
    cur = None
    for seg in [s.strip() for s in m.group(2).strip().strip("[]").split(",")]:
        seg = seg.strip("[] ")
        if not seg:
            continue
        nm = re.match(r"^(새\s*파일|new\s*file)\s*[:：]\s*(.+)$", seg, re.I)
        if nm:
            got = [p.replace("\\", "/") for p in PATH_RE.findall(nm.group(2))]
            out["new_files"] += got
            if not got:
                issues.append(f"'새 파일' 칸에서 경로를 읽지 못함: {seg}")
            continue
        head, dot, tail = seg.partition("·")
        if dot or (PATH_RE.fullmatch(seg) and not seg.endswith("()")):
            cur = head.strip().replace("\\", "/") or None
            if cur is None:
                issues.append(f"파일 칸이 비어 있음: {seg}")
            elif not PATH_RE.fullmatch(cur):
                issues.append(f"파일 경로로 읽지 못함: {cur}")
            if cur and cur not in out["files"]:
                out["files"].append(cur)
            names = tail if dot else ""
        else:
            names = seg            # 앞 파일의 함수를 쉼표로 이어 적은 경우: 'a.py · f(), g()'
        for nm2 in [x.strip().removesuffix("()").strip() for x in names.split("·") if x.strip()]:
            if not cur:
                issues.append(f"파일 없이 적힌 함수: {nm2}")
            elif not re.fullmatch(r"[A-Za-z_][\w.]*", nm2):
                issues.append(f"함수 이름으로 읽지 못함: {nm2}")
            else:
                out["symbols"].append((cur, nm2))
    if not (out["files"] or out["new_files"]):
        issues.append("대상이 비어 있음")
    both = sorted(set(out["files"]) & set(out["new_files"]))
    if both:
        issues.append(f"기존 대상과 새 파일 칸에 함께 적힘: {', '.join(both)}")
    return out, issues


def parse_targets(task: str) -> dict | None:
    """'대상: a.py · f(), g()[, 새 파일: b.py]' → {'files', 'symbols': [(path, name)], 'new_files'}. 첫 줄이 아니면 None."""
    return _parse_first(task)[0]


def norm_path(p: str) -> str:
    p = p.replace("\\", "/").strip()
    return p[2:] if p.startswith("./") else p


def parse_ticket(task: str, files: list[str] | None = None) -> dict:
    """티켓 입력을 하나의 구조로. files = 먼저 읽을 파일(워커 프롬프트에 붙음), 첫 줄 = 변경 의도(대상 · 새 파일).
    {'first_line': none|ok|partial, 'targets', 'read_files', 'check_files'(기준 커밋에서 존재 · 크기를 볼 파일),
     'read_only'(읽기만 할 참고 파일), 'issues'(첫 줄을 다 못 읽은 이유), 'relation'(files 와 첫 줄이 어긋난 이유)}"""
    t, issues = _parse_first(task)
    read = list(dict.fromkeys(norm_path(f) for f in (files or [])))
    out = {"first_line": "none" if t is None else ("partial" if issues else "ok"), "targets": t,
           "read_files": read, "issues": issues, "relation": [], "read_only": []}
    new = set(t["new_files"]) if t else set()
    tf = list(t["files"]) if t else []
    out["check_files"] = list(dict.fromkeys([f for f in read if f not in new] + [f for f in tf if f not in new]))
    if t is not None and read:
        scope = set(tf) | new
        miss = [f for f in tf if f not in read]
        if miss:
            out["relation"].append(f"첫 줄 대상 파일이 files 에 없다(워커가 먼저 읽지 않는다): {', '.join(miss)}")
        out["read_only"] = [f for f in read if f not in scope]
        if scope and not (set(read) & scope):
            out["relation"].append(f"files 와 첫 줄 범위가 겹치지 않는다: files={read}, 대상={sorted(scope)}")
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


def _owner_map(path: str, src: str | None):
    """줄 번호 → ('sym', id) · ('class', id) · ('import', None) · ('module', None) · None(빈 줄 · 주석). 파싱 실패면 'error'."""
    if src is None:
        return None
    nodes = index_source(path, src)[0]
    if nodes[0].get("error"):
        return "error"
    funcs = sorted((n for n in nodes if n["kind"] in FUNC_KINDS), key=lambda n: n["end"] - n["start"])
    classes = [n for n in nodes if n["kind"] == "class"]
    imps = nodes[0].get("import_spans", [])
    lines = src.splitlines()

    def owner(ln: int):
        for n in funcs:
            if n["start"] <= ln <= n["end"]:
                return ("sym", n["id"])
        text = lines[ln - 1].strip() if 0 < ln <= len(lines) else ""
        if not text or text.startswith("#"):
            return None
        for n in classes:
            if n["start"] <= ln <= n["end"]:
                return ("class", n["id"])
        if any(s <= ln <= e for s, e in imps):
            return ("import", None)
        return ("module", None)
    return owner


def changed_symbols(path: str, before: str | None, after: str | None) -> dict:
    """변경 전후 원본을 줄 단위로 맞춰 바뀐 정의를 찾는다. 지운 줄은 이전 AST, 더한 줄은 새 AST 에 붙인다.
    {'before': {id}, 'after': {id}, 'outside': [(종류, 'before'|'after', 줄)], 'parse_errors': ['before'|'after']}"""
    res = {"before": set(), "after": set(), "outside": [], "parse_errors": []}
    ob, oa = _owner_map(path, before), _owner_map(path, after)
    for side, o in (("before", ob), ("after", oa)):
        if o == "error":
            res["parse_errors"].append(side)
    a, b = (before or "").splitlines(), (after or "").splitlines()
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        for side, o, lo, hi in (("before", ob, i1, i2), ("after", oa, j1, j2)):
            if not callable(o):
                continue
            for ln in range(lo + 1, hi + 1):
                w = o(ln)
                if w is None:
                    continue
                if w[0] == "sym":
                    res[side].add(w[1])
                else:
                    res["outside"].append((w[0], side, ln))
    return res


def _spans(lines: list[int]) -> str:
    out, s = [], None
    for x in sorted(set(lines)):
        if s is None or x != e + 1:
            if s is not None:
                out.append(f"{s}" if s == e else f"{s}-{e}")
            s = x
        e = x
    if s is not None:
        out.append(f"{s}" if s == e else f"{s}-{e}")
    return ",".join(out)


OUTSIDE_LABEL = {"import": "import", "module": "모듈 전역", "class": "클래스 본문"}


def scope_check(repo: str | Path, base: str, after_root: str | Path, changed: list[tuple[str, str]],
                targets: dict | None, base_idx: dict | None = None) -> dict:
    """changed = [(상태 A/M/D, 경로)]. 반환 {'warnings', 'new_symbols', 'out_of_scope', 'touched', 'outside',
    'parse_errors', 'unresolved_targets'}. 경고만 낸다(결과 · 편집을 막지 않는다).
    targets 가 없으면 범위 검사는 하지 않고 중복 이름 · 파싱 실패만 본다.
    첫 줄에 함수까지 적은 파일은 함수 단위로 본다: 적지 않은 기존 함수를 바꿨는지, 대상이 안 바뀌었는지, 함수 밖 변경."""
    warns, new_syms, oos = [], [], []
    touched_all, outside_all, perr, unresolved = [], [], [], []
    allowed = set(targets["files"] + targets["new_files"]) if targets else None
    tsyms = {(p, n.split(".")[-1]) for p, n in targets["symbols"]} if targets else set()
    if base_idx is None:
        base_idx = build(repo, base)
    existing: dict[str, list[str]] = {}
    for n in symbols(base_idx):
        existing.setdefault(n["name"], []).append(n["id"])
    # 첫 줄 함수 → 기준 ID (파일 안에서 후보가 하나일 때만 확정)
    want: dict[str, set] = {}
    hold: dict[str, dict] = {}
    for p, nm in (targets["symbols"] if targets else []):
        r = resolve_in_file(base_idx, p, nm)
        if r["status"] == "resolved":
            want.setdefault(p, set()).add(r["id"])
        elif r["status"] == "ambiguous":
            hold.setdefault(p, {}).update({c: nm for c in r["candidates"]})
            want.setdefault(p, set())
            unresolved.append(f"{p}::{nm} (후보 {len(r['candidates'])}개)")
        else:
            want.setdefault(p, set()).add(f"{p}::{nm}")     # 기준 커밋에 없음 — 새로 만드는 함수로 본다
    for st, path in changed:
        path = path.replace("\\", "/")
        if allowed is not None and path not in allowed:
            oos.append(path)
            warns.append(f"첫 줄에 없는 파일을 {'만들었다' if st == 'A' else '고쳤다'}: {path}")
        if not path.endswith(".py"):
            continue
        p = Path(after_root) / path
        after = p.read_text(encoding="utf-8", errors="replace") if (st != "D" and p.is_file()) else None
        before = read_src(repo, path, base) if st != "A" else None
        cs = changed_symbols(path, before, after)
        for side in cs["parse_errors"]:
            perr.append(f"{path} ({'변경 전' if side == 'before' else '변경 후'})")
            warns.append(f"파싱 실패로 함수 대조를 못 했다: {path} ({'변경 전' if side == 'before' else '변경 후'})")
        base_q = {f"{path}::{q}" for q in _quals(before)}
        after_q = {f"{path}::{q}" for q in _quals(after)}
        mod = sorted((cs["before"] | cs["after"]) & base_q)
        touched_all += mod
        by_kind: dict[str, list[int]] = {}
        for kind, side, ln in cs["outside"]:
            by_kind.setdefault(kind, []).append(ln)
        outs = [f"{path} {OUTSIDE_LABEL[k]} {_spans(v)}줄" for k, v in by_kind.items()]
        outside_all += outs
        if path in want and path in (allowed or set()):           # 함수까지 적은 파일만 함수 단위로 본다
            for i in mod:
                if i in want[path]:
                    continue
                verb = "지웠다" if i not in after_q else "고쳤다"
                if i in hold.get(path, {}):
                    warns.append(f"판정 보류: {i} 를 {verb} — 첫 줄의 '{hold[path][i]}' 는 이 파일에 후보가 여럿이다")
                else:
                    warns.append(f"첫 줄에 없는 기존 함수를 {verb}: {i}")
            warns += [f"함수 밖 변경: {o}" for o in outs]
        if st != "D":
            for q in sorted(_quals(after) - _quals(before)):
                name = q.split(".")[-1]
                new_syms.append(f"{path}::{q}")
                if targets is not None and (path, name) not in tsyms and not _is_test(path, name):
                    warns.append(f"첫 줄에 없는 새 정의: {path}::{q}")
                if name.startswith("__") or name in COMMON_NAMES or _is_test(path, name) or not specific(name):
                    continue
                dup = [i for i in existing.get(name, []) if not i.startswith(path + "::")]
                if dup:
                    warns.append(f"같은 이름이 이미 있다(중복 도우미?): {path}::{q} ↔ {', '.join(dup[:3])}")
    touched_set = set(touched_all) | set(new_syms)
    for p, ids in want.items():
        for i in sorted(ids):
            if i not in touched_set:
                warns.append(f"첫 줄의 대상이 바뀌지 않았다: {i}")
    return {"warnings": warns, "new_symbols": new_syms, "out_of_scope": oos, "touched": sorted(set(touched_all)),
            "outside": outside_all, "parse_errors": perr, "unresolved_targets": unresolved}


# ── 지휘자 조회 CLI ───────────────────────────────────────────────────────────
def _fmt(n: dict) -> str:
    return f"{n['id']}  {n['start']}-{n['end']}  {n.get('sig', n['kind'])}"


def _test_id(n: dict) -> str:
    return n["path"] + "::" + n["qual"].replace(".", "::")


QUERIES = ("outline", "find", "resolve", "callers", "tests", "stats")


def query(repo: str | Path, ref: str | None, cmd: str, arg: str | None = None) -> list[str]:
    """지휘자 조회 결과 줄들. outline(파일) · find(이름 검색) · resolve · callers · tests(이름 또는 기준 ID) · stats.
    callers · tests 는 대상이 하나로 정해질 때만 답한다(여럿이면 '판정 보류'). '후보 ' 로 시작하는 줄은 수신 객체를
    특정하지 못한 같은 이름 호출이다. tests 는 호출 관계일 뿐 검증 · 커버리지가 아니다."""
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
            k = x["kind"] + (f"_{x['how']}" if "how" in x else "")
            kinds[k] = kinds.get(k, 0) + 1
        return [json.dumps(kinds, ensure_ascii=False)]
    if cmd not in QUERIES:
        raise ValueError(f"알 수 없는 조회 {cmd}")
    if not arg:
        raise ValueError(f"{cmd} 에는 이름이나 기준 ID 가 필요하다")
    byid = {n["id"]: n for n in idx["nodes"]}
    r = resolve(idx, arg)
    if cmd == "find":
        hits = [byid[i] for i in r["candidates"]]
        if not hits and "::" not in arg:          # 이름 검색: 경로 없이 qual 일부로도
            hits = [n for n in symbols(idx) if arg in (n["name"], n["qual"])]
        return [_fmt(n) for n in hits] or ["(없음)"]
    if cmd == "resolve":
        if r["status"] == "resolved":
            return [f"resolved {r['id']}"]
        return [f"{r['status']} {arg}"] + [f"후보 {c}" for c in r["candidates"]]
    if r["status"] == "ambiguous":
        return [f"(판정 보류) '{arg}' 후보 {len(r['candidates'])}개: {', '.join(r['candidates'])} — 경로::클래스.함수 로 다시 조회"]
    if r["status"] == "missing":
        return ["(없음)"]
    kind = "calls" if cmd == "callers" else "test_calls"
    es = [e for e in idx["edges"] if e["kind"] == kind and e["to"] == r["id"] and e["from"] in byid]
    show = _fmt if cmd == "callers" else _test_id
    sure = sorted({show(byid[e["from"]]) for e in es if e["how"] == "resolved"})
    maybe = sorted({show(byid[e["from"]]) for e in es if e["how"] == "candidate"} - set(sure))
    return (sure + [f"후보 {x}" for x in maybe]) or ["(없음)"]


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
