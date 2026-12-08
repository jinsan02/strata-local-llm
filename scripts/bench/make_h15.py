"""H15 학습 세트 만들기 — docs/h15-plan-20261208.md 3절. mine_h15.py 의 후보(work/stage/h15/candidates.json)에서
버그 고치기 12 · 기능 채우기 6 · 테스트 작성 6 을 골라 configs/eval/h15-train/<과제>/ 에 쓴다(형식은 Y · T 세트와 같다).
숨은 테스트는 '버그에서 실제로 깨진 테스트'만 남긴 사본이다(채점기 ran_all 은 skip 을 통과로 치지 않는다).
평가 세트(X3 · Y · T)와 겹치는 함수는 mine 단계에서 이미 뺐다.

    python scripts/bench/make_h15.py
"""
from __future__ import annotations

import json
import random
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_t  # noqa: E402  (remove_tests · PROMPT 재사용)
import mine_h15 as M  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "configs" / "eval" / "h15-train"
NL = "\n"
B = chr(92)
QUOTA = {"bug": {"packaging": 8, "flask": 4}, "feat": {"packaging": 4, "flask": 2}, "test": {"packaging": 4, "flask": 2}}
PER_MODULE = {"bug": 2, "feat": 1, "test": 1}
PARETO = {"bug": 4, "feat": 2, "test": 2}   # 각 종류의 마지막 n개 = GEPA 검증용, 나머지 = 되먹임용

BUG_PROMPT = """기존 테스트 일부가 실패한다. 원인을 찾아 소스 코드를 고쳐라.

실패한 테스트: {ids}

```
{log}
```

- 원인이 있는 곳을 고쳐라. 증상이 보이는 곳에 예외 처리를 덧붙이는 식으로 덮지 마라.
- 테스트 파일은 고치지 마라.
"""
FEAT_PROMPT = """`{qual}` (`{file}`) 의 구현이 빠져 있다(지금은 `raise NotImplementedError`).
문서 문자열 · 이 함수를 부르는 코드 · 기존 테스트에 맞게 구현하라.

- 이 함수 밖의 코드는 고치지 마라(필요하면 같은 모듈의 기존 도우미를 불러 써도 된다).
- 테스트 파일은 고치지 마라.
"""
TEST_COVER = "문서에 적힌 동작, 정상 입력과 경계 입력, 잘못된 입력일 때의 결과나 예외"


def short(q: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", q.split(".")[-1].lower()).strip("_")
    return s[:22] or "fn"


def mod_dotted(rel: str) -> str:
    return rel.removeprefix("src/").removesuffix(".py").removesuffix("/__init__").replace("/", ".")


def pytest_full(d, repo, tests):
    py = M.REPOS[repo][2]
    env = {**M.os.environ, "PYTHONPATH": str(d / "src"), "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}
    r = subprocess.run([py, "-m", "pytest", "-q", "-rf", "-p", "no:cacheprovider", "-o", "addopts=", "--tb=short", *tests],
                       cwd=d, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=300)
    out = r.stdout.replace(str(d).replace(B, "/"), ".").replace(str(d), ".")
    return r.returncode, out, re.findall(r"^FAILED (\S+)", out, flags=re.M)


def test_names(ids):
    """'tests/x.py::Cls::test_a[p]' -> ('tests/x.py', 'test_a')"""
    out = set()
    for i in ids:
        parts = i.split(" ")[0].split("::")
        out.add((parts[0], re.sub(r"\[.*$", "", parts[-1])))
    return out


def keep_only(text: str, keep: set[str]) -> str:
    """keep 에 없는 test 함수 · 메서드를 지운다(make_t.remove_tests 를 반대로)."""
    import ast
    names = set()
    for n in ast.walk(ast.parse(text)):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test") and n.name not in keep:
            names.add(n.name)
    new, _ = make_t.remove_tests(text, names, by_name=True)
    return new


def fail_log(out: str) -> str:
    lines = out.splitlines()
    k = next((i for i, ln in enumerate(lines) if "FAILURES" in ln), 0)
    end = next((i for i, ln in enumerate(lines) if "short test summary" in ln), len(lines))
    return NL.join(lines[k:min(end, k + 60)]).rstrip()


def put(task, rel, text):
    p = OUT / task / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8", newline=NL)


def select(cands):
    rnd = random.Random(1208)
    cands = sorted(cands, key=lambda c: (c["repo"], c["file"], c["func"], c.get("line", 0), c.get("op", "")))
    rnd.shuffle(cands)
    used, picks = set(), {"bug": [], "feat": [], "test": []}
    per_mod = {k: Counter() for k in picks}
    per_repo = {k: Counter() for k in picks}

    soft = [False]

    def ok(kind, c):
        """1차: 저장소별 할당 · 모듈당 상한. 2차(soft, 후보가 모자랄 때): 합계 할당만 지키고 모듈당 상한 +1."""
        if (c["file"], c["func"]) in used:
            return False
        if soft[0]:
            return (per_mod[kind][c["file"]] < PER_MODULE[kind] + 1
                    and sum(per_repo[kind].values()) < sum(QUOTA[kind].values()))
        return per_mod[kind][c["file"]] < PER_MODULE[kind] and per_repo[kind][c["repo"]] < QUOTA[kind][c["repo"]]

    def take(kind, c, extra=None):
        used.add((c["file"], c["func"]))
        per_mod[kind][c["file"]] += 1
        per_repo[kind][c["repo"]] += 1
        picks[kind].append({**c, **(extra or {})})

    # 테스트 작성: 같은 함수에서 같은 테스트 파일로 잡히는 돌연변이 6개 이상
    by_fn = {}
    for c in cands:
        if c["kind"] == "mut" and c["rc"] == 1 and c["n_failed"] >= 1:
            main = Counter(f.split("::")[0] for f in c["failed"]).most_common(1)[0][0]
            by_fn.setdefault((c["repo"], c["file"], c["func"], main), []).append(c)
    for soft[0] in (False, True):
        for (repo, rel, fn, main), ms in sorted(by_fn.items(), key=lambda kv: (-len(kv[1]), kv[0])):
            uniq = {(m["line"], m["new"]): m for m in ms}
            if len(uniq) >= 6 and ok("test", ms[0]):
                take("test", ms[0], {"main_test": main, "mutants": list(uniq.values())[:10]})
        for c in cands:
            if c["kind"] == "stub" and c["rc"] == 1 and 2 <= c["n_failed"] <= 15 and 8 <= c["body_lines"] <= 35 and ok("feat", c):
                take("feat", c)
        for c in cands:
            if c["kind"] == "mut" and c["rc"] == 1 and 1 <= c["n_failed"] <= 8 and ok("bug", c):
                take("bug", c)
    return picks


def mutate_text(text, c):
    lines = text.splitlines(keepends=True)
    assert lines[c["line"] - 1].rstrip("\n") == c["old"], (c["file"], c["line"])
    lines[c["line"] - 1] = c["new"] + "\n"
    return "".join(lines)


def build_hidden_task(kind, idx, c):
    repo, rel = c["repo"], c["file"]
    name = f"h15_{kind[0]}{idx:02d}_{short(c['func'])}"
    d = M.clone(name, repo)
    p = d / rel
    orig = p.read_text(encoding="utf-8")
    funcs = M.functions(orig)
    if kind == "bug":
        bad = mutate_text(orig, c)
    else:
        f = next(f for f in funcs if f[0] == c["func"])
        bad = M.stub_body(orig, f)
    p.write_text(bad, encoding="utf-8", newline=NL)
    setup = M.git(d, "diff")
    rc, out, failed = pytest_full(d, repo, c["tests"])
    assert rc == 1 and failed, (name, rc)
    M.git(d, "-c", "user.email=h@h", "-c", "user.name=h", "commit", "-qam", "setup")
    p.write_text(orig, encoding="utf-8", newline=NL)
    ref = M.git(d, "diff")
    names = test_names(failed)
    main = Counter(f for f, _ in names).most_common(1)[0][0]
    hidden = keep_only((d / main).read_text(encoding="utf-8"), {n for f, n in names if f == main})
    put(name, "private/setup.patch", setup)
    put(name, "private/ref.patch", ref)
    put(name, "private/test_x3_hidden.py", hidden)
    if kind == "bug":
        ids = ", ".join(f"`{i}`" for i in failed[:6]) + (f" 외 {len(failed) - 6}개" if len(failed) > 6 else "")
        put(name, "prompt.md", BUG_PROMPT.format(ids=ids, log=fail_log(out)))
    else:
        put(name, "prompt.md", FEAT_PROMPT.format(qual=c["func"], file=rel))
    cfg = {"task": name, "type": "H15 학습: 버그 고치기(실패 테스트)" if kind == "bug" else "H15 학습: 기능 채우기",
           "repo": repo, "setup_patch": "private/setup.patch", "required_files": [rel], "regress": c["tests"],
           "hidden_test": "private/test_x3_hidden.py", "ref_patch": "private/ref.patch", "bug_task": True,
           "source": {"file": rel, "func": c["func"], **({"op": c["op"], "line": c["line"]} if kind == "bug" else {})}}
    put(name, "task.json", json.dumps(cfg, ensure_ascii=False, indent=1) + NL)
    M.rmtree(d)
    return name, {"failed": len(failed), "hidden_from": main}


def build_test_task(idx, c):
    repo, rel, main = c["repo"], c["file"], c["main_test"]
    name = f"h15_t{idx:02d}_{short(c['func'])}"
    d = M.clone(name, repo)
    p = d / rel
    orig = p.read_text(encoding="utf-8")
    kill_names, muts = set(), []
    for m in c["mutants"]:
        p.write_text(mutate_text(orig, m), encoding="utf-8", newline=NL)
        rc, _, failed = pytest_full(d, repo, [main])
        p.write_text(orig, encoding="utf-8", newline=NL)
        if rc == 1 and failed:
            kill_names |= {n for f, n in test_names(failed) if f == main}
            muts.append(m)
    assert len(muts) >= 6, (name, len(muts))
    tp = d / main
    ref_text = tp.read_text(encoding="utf-8")
    new, removed = make_t.remove_tests(ref_text, kill_names, by_name=True)
    tp.write_text(new, encoding="utf-8", newline=NL)
    put(name, "private/setup.patch", M.git(d, "diff"))
    M.git(d, "-c", "user.email=h@h", "-c", "user.name=h", "commit", "-qam", "setup")
    for k, m in enumerate(muts, 1):
        p.write_text(mutate_text(orig, m), encoding="utf-8", newline=NL)
        put(name, f"private/mutants/m{k:02d}_{re.sub(r'[^a-z0-9]+', '_', m['op'].lower()).strip('_')}.patch", M.git(d, "diff"))
        p.write_text(orig, encoding="utf-8", newline=NL)
    test_file = f"tests/test_{name}.py"
    put(name, "private/ref_test.py", ref_text)
    put(name, "prompt.md", make_t.PROMPT.format(target=f"{mod_dotted(rel)}.{c['func']}", test_file=test_file, cover=TEST_COVER))
    cfg = {"task": name, "type": "H15 학습: 테스트 쓰기(돌연변이 채점)", "repo": repo, "grade": "mutants",
           "setup_patch": "private/setup.patch", "test_file": test_file, "write_allow": [test_file],
           "kill_min": -(-7 * len(muts) // 10), "required_files": [rel], "regress": c["tests"], "ref_test": "private/ref_test.py",
           "source": {"file": rel, "func": c["func"], "removed_tests": removed}}
    put(name, "task.json", json.dumps(cfg, ensure_ascii=False, indent=1) + NL)
    M.rmtree(d)
    return name, {"mutants": len(muts), "removed": len(removed)}


def main():
    cand = json.loads((ROOT / "work" / "stage" / "h15" / "candidates.json").read_text(encoding="utf-8"))["candidates"]
    picks = select(cand)
    short_of = {k: sum(QUOTA[k].values()) - len(v) for k, v in picks.items() if len(v) < sum(QUOTA[k].values())}
    if short_of:
        raise SystemExit(f"후보가 모자란다: {short_of}")
    if OUT.exists():
        shutil.rmtree(OUT)
    report, split = {}, {"feedback": [], "pareto": []}
    for kind in ("bug", "feat", "test"):
        names = []
        for i, c in enumerate(picks[kind], 1):
            name, info = build_test_task(i, c) if kind == "test" else build_hidden_task(kind, i, c)
            report[name] = {"repo": c["repo"], "file": c["file"], "func": c["func"], **info}
            names.append(name)
            print(name, json.dumps(report[name], ensure_ascii=False), flush=True)
        split["pareto"] += names[-PARETO[kind]:]
        split["feedback"] += names[:-PARETO[kind]]
    (OUT / "split.json").write_text(json.dumps(split, ensure_ascii=False, indent=1) + NL, encoding="utf-8")
    (OUT / "build.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + NL, encoding="utf-8")
    print("feedback", len(split["feedback"]), "pareto", len(split["pareto"]))


if __name__ == "__main__":
    main()
