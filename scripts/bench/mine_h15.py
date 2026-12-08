"""H15 학습 세트 후보 캐기 (CPU, GPU 없음) — docs/h15-plan-20261208.md 3절.
평가 세트(X3 · Y · T)가 건드리지 않는 함수에 한 토큰짜리 돌연변이를 넣고, 그 모듈의 기존 테스트가 몇 개 깨지는지 잰다.
함수 본문을 NotImplementedError 로 바꾼 경우(기능 과제 후보)도 잰다. 결과: work/stage/h15/candidates.json

    python scripts/bench/mine_h15.py [--per-module 45] [--workers 4]
"""
from __future__ import annotations

import argparse
import ast
import io
import json
import os
import random
import re
import subprocess
import sys
import tokenize
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "bench"))
import run_x3 as X  # noqa: E402

OUT = ROOT / "work" / "stage" / "h15" / "candidates.json"
WORK = ROOT / "work" / "h15-mine"
REPOS = {"packaging": ("C:/strata-lab/work/packaging-src", "6a69a83d8d89c6a01d554a8ad1b420cbb45fb4bc",
                       "C:/ProgramData/anaconda3/envs/x3_packaging/python.exe"),
         "flask": ("C:/strata-lab/work/swe/pallets__flask-5014-src", "7ee9ceb71e868944a46e1ff00b506772a53a4f1d",
                   "C:/ProgramData/anaconda3/envs/swe_flask_5014/python.exe")}
MODULES = [
    ("packaging", "src/packaging/licenses/__init__.py", ["tests/test_licenses.py"]),
    ("packaging", "src/packaging/requirements.py", ["tests/test_requirements.py"]),
    ("packaging", "src/packaging/direct_url.py", ["tests/test_direct_url.py"]),
    ("packaging", "src/packaging/_tokenizer.py", ["tests/test_tokenizer.py", "tests/test_requirements.py"]),
    ("packaging", "src/packaging/_parser.py", ["tests/test_requirements.py", "tests/test_markers.py"]),
    ("packaging", "src/packaging/markers.py", ["tests/test_markers.py"]),
    ("packaging", "src/packaging/specifiers.py", ["tests/test_specifiers.py"]),
    ("packaging", "src/packaging/tags.py", ["tests/test_tags.py"]),
    ("packaging", "src/packaging/ranges.py", ["tests/test_ranges.py"]),
    ("packaging", "src/packaging/pylock.py", ["tests/test_pylock.py"]),
    ("flask", "src/flask/helpers.py", ["tests/test_helpers.py"]),
    ("flask", "src/flask/blueprints.py", ["tests/test_blueprints.py"]),
    ("flask", "src/flask/cli.py", ["tests/test_cli.py"]),
    ("flask", "src/flask/json/provider.py", ["tests/test_json.py"]),
    ("flask", "src/flask/views.py", ["tests/test_views.py"]),
    ("flask", "src/flask/ctx.py", ["tests/test_reqctx.py", "tests/test_appctx.py"]),
    ("flask", "src/flask/testing.py", ["tests/test_testing.py"]),
    ("flask", "src/flask/templating.py", ["tests/test_templating.py"]),
    ("flask", "src/flask/scaffold.py", ["tests/test_blueprints.py", "tests/test_views.py"]),
]
EVAL_DIRS = [ROOT / "configs" / "eval" / d for d in ("x3-packaging", "y-set", "t-set")]
SWAP_OP = {"==": "!=", "!=": "==", "<": "<=", "<=": "<", ">": ">=", ">=": ">", "+": "-", "-": "+"}
SWAP_NAME = {"and": "or", "or": "and", "True": "False", "False": "True"}
SWAP_NUM = {"0": "1", "1": "0", "2": "1"}


def git(root, *a, check=True):
    return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, encoding="utf-8", check=check).stdout


def rmtree(p):
    subprocess.run(["cmd", "/c", "rmdir", "/s", "/q", str(p)], capture_output=True)


def clone(name, repo):
    d = WORK / name
    if d.exists():
        rmtree(d)
    WORK.mkdir(parents=True, exist_ok=True)
    src, commit, _ = REPOS[repo]
    subprocess.run(["git", "clone", "-q", "--no-checkout", src, str(d)], check=True)
    git(d, "config", "core.autocrlf", "false")
    git(d, "checkout", "-q", commit)
    return d


def functions(text: str):
    """(qualname, 시작줄, 끝줄, 본문 첫 줄, docstring 유무) — 가장 안쪽 함수 판정용으로 전부."""
    out = []

    def walk(node, prefix):
        for n in ast.iter_child_nodes(node):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                q = prefix + n.name
                doc = ast.get_docstring(n) is not None
                body0 = n.body[1].lineno if doc and len(n.body) > 1 else n.body[0].lineno
                out.append((q, n.lineno, n.end_lineno, body0, doc))
                walk(n, q + ".")
            elif isinstance(n, ast.ClassDef):
                walk(n, prefix + n.name + ".")
    walk(ast.parse(text), "")
    return out


def innermost(funcs, line):
    hit = [f for f in funcs if f[1] <= line <= f[2]]
    return min(hit, key=lambda f: f[2] - f[1])[0] if hit else None


def eval_touched(bases: dict) -> set:
    """평가 세트 패치가 바꾸는 (파일, 함수). 삽입 위치의 함수도 포함(보수적)."""
    touched = set()
    for d in EVAL_DIRS:
        for p in d.rglob("*.patch"):
            path, old = None, 0
            for ln in p.read_text(encoding="utf-8", errors="replace").splitlines():
                if ln.startswith("--- a/"):
                    path = ln[6:].strip()
                elif m := re.match(r"@@ -(\d+)", ln):
                    old = int(m.group(1))
                elif path and path in bases and ln[:1] in (" ", "-", "+"):
                    if ln[:1] in "-+":
                        q = innermost(bases[path], old)
                        if q:
                            touched.add((path, q))
                    if ln[:1] in " -":
                        old += 1
    return touched


def mutations(text: str, f):
    """함수 본문(docstring 제외) 안의 한 토큰 돌연변이: (줄, 열 시작, 열 끝, 새 문자열, 종류)."""
    q, s, e, body0, _ = f
    out = []
    toks = list(tokenize.generate_tokens(io.StringIO(text).readline))
    for i, t in enumerate(toks):
        (r, c0), (r2, c1) = t.start, t.end
        if r < body0 or r2 > e or r != r2:
            continue
        if t.type == tokenize.OP and t.string in SWAP_OP:
            if t.string in "+-" and i and toks[i - 1].string in ("(", ",", "=", "[", "return", ":"):
                continue   # 단항 부호는 건너뜀
            out.append((r, c0, c1, SWAP_OP[t.string], f"op {t.string}->{SWAP_OP[t.string]}"))
        elif t.type == tokenize.NAME and t.string in SWAP_NAME:
            out.append((r, c0, c1, SWAP_NAME[t.string], f"name {t.string}->{SWAP_NAME[t.string]}"))
        elif t.type == tokenize.NAME and t.string == "not" and i + 1 < len(toks) and toks[i + 1].start == (r, c1 + 1):
            out.append((r, c0, c1 + 1, "", "drop not"))
        elif t.type == tokenize.NUMBER and t.string in SWAP_NUM:
            out.append((r, c0, c1, SWAP_NUM[t.string], f"num {t.string}->{SWAP_NUM[t.string]}"))
    return out


def apply_mut(text, m):
    lines = text.splitlines(keepends=True)
    r, c0, c1, new, _ = m
    ln = lines[r - 1]
    lines[r - 1] = ln[:c0] + new + ln[c1:]
    return "".join(lines), ln.rstrip("\n"), lines[r - 1].rstrip("\n")


def stub_body(text, f):
    """docstring 은 두고 본문을 raise NotImplementedError 로."""
    q, s, e, body0, doc = f
    lines = text.splitlines(keepends=True)
    ind = re.match(r"\s*", lines[body0 - 1]).group(0)
    return "".join(lines[:body0 - 1] + [ind + "raise NotImplementedError\n"] + lines[e:])


def run_tests(d, repo, tests):
    py = REPOS[repo][2]
    env = {**os.environ, "PYTHONPATH": str(d / "src"), "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}
    try:
        r = subprocess.run([py, "-m", "pytest", "-q", "-rf", "-p", "no:cacheprovider", "-o", "addopts=", "--maxfail=40", *tests],
                           cwd=d, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=180)
    except subprocess.TimeoutExpired:
        return {"rc": "timeout", "failed": [], "passed": 0}
    failed = re.findall(r"^FAILED (\S+)", r.stdout, flags=re.M)
    passed = int(m.group(1)) if (m := re.search(r"(\d+) passed", r.stdout)) else 0
    return {"rc": r.returncode, "failed": failed, "passed": passed}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-module", type=int, default=45)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit-jobs", type=int, default=0, help="시험용: 작업 수 제한")
    a = ap.parse_args()
    rnd = random.Random(1208)
    leak = {t.split(".")[-1] for t in X.eval_leak_terms()}

    probe = {repo: clone(f"probe-{repo}", repo) for repo in REPOS}
    bases = {rel: functions((probe[repo] / rel).read_text(encoding="utf-8")) for repo, rel, _ in MODULES}
    touched = eval_touched(bases)
    jobs, report = [], {"touched": sorted(f"{p}::{q}" for p, q in touched), "modules": {}}
    for repo, rel, tests in MODULES:
        base_run = run_tests(probe[repo], repo, tests)
        ok = base_run["rc"] == 0
        report["modules"][rel] = {"base_rc": base_run["rc"], "base_passed": base_run["passed"], "base_failed": base_run["failed"][:5]}
        if not ok:
            print("건너뜀(원본 실패)", rel, base_run["rc"], base_run["failed"][:3], flush=True)
            continue
        text = (probe[repo] / rel).read_text(encoding="utf-8")
        elig = [f for f in bases[rel] if (rel, f[0]) not in touched and f[0].split(".")[-1] not in leak
                and not f[0].split(".")[-1].startswith("__")]
        muts = [(f[0], m) for f in elig for m in mutations(text, f)]
        rnd.shuffle(muts)
        for q, m in muts[:a.per_module]:
            jobs.append(("mut", repo, rel, tests, q, m))
        for f in elig:
            if f[4] and 6 <= f[2] - f[3] + 1 <= 45:
                jobs.append(("stub", repo, rel, tests, f[0], f))
        print(rel, "함수", len(bases[rel]), "대상", len(elig), "돌연변이", min(len(muts), a.per_module), flush=True)
    if a.limit_jobs:
        jobs = jobs[:a.limit_jobs]
    for d in probe.values():
        rmtree(d)

    def worker(k):
        mine = jobs[k::a.workers]
        dirs = {repo: clone(f"w{k}-{repo}", repo) for repo in REPOS}
        res = []
        for kind, repo, rel, tests, q, m in mine:
            d = dirs[repo]
            p = d / rel
            orig = p.read_text(encoding="utf-8")
            if kind == "mut":
                new, old_ln, new_ln = apply_mut(orig, m)
                rec = {"kind": kind, "repo": repo, "file": rel, "func": q, "line": m[0], "op": m[4], "old": old_ln, "new": new_ln}
            else:
                new = stub_body(orig, m)
                rec = {"kind": kind, "repo": repo, "file": rel, "func": q, "lines": [m[1], m[2]], "body_lines": m[2] - m[3] + 1}
            p.write_text(new, encoding="utf-8", newline="\n")
            r = run_tests(d, repo, tests)
            p.write_text(orig, encoding="utf-8", newline="\n")
            rec.update({"tests": tests, "rc": r["rc"], "n_failed": len(r["failed"]), "failed": r["failed"][:12]})
            res.append(rec)
        for d in dirs.values():
            rmtree(d)
        return res

    with ThreadPoolExecutor(a.workers) as ex:
        cands = [r for part in ex.map(worker, range(a.workers)) for r in part]
    report["candidates"] = cands
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    killed = [c for c in cands if c["kind"] == "mut" and c["rc"] == 1]
    print("후보", len(cands), "잡힌 돌연변이", len(killed), "->", OUT, flush=True)


if __name__ == "__main__":
    main()
