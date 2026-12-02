"""배치 묶음 점검(scripts/worker/batch.py) 단위 테스트 (12-02, docs/batch-plan-20261202.md).

서버 · 모델 · GPU 없이 git 만으로 돈다. 시작 전 겹침 점검과 끝난 diff 의 차례 적용(충돌 · all.diff)을 본다.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "worker"))
import batch  # noqa: E402

CALC = "def add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return a + b\n"


def T(tid, first="", files=None):
    return {"id": tid, "task": (first + "\n" if first else "") + "고쳐라.", **({"files": files} if files else {})}


def test_plan_levels():
    p = batch.plan([
        T("a", "대상: calc.py · add()"),
        T("b", "대상: calc.py · sub()"),          # 같은 파일 다른 함수 → file
        T("c", "대상: calc.py · add(), 새 파일: x.py"),  # a 와 같은 함수 → high
        T("d", files=["calc.py"]),                # 함수 모름 → 파일 전체라 high
        T("e"),                                   # 범위 모름
    ])
    lv = {(x["a"], x["b"]): x["level"] for x in p["overlaps"]}
    assert lv[("a", "b")] == "file"
    assert lv[("a", "c")] == "high" and p["overlaps"][1]["same_symbols"] == {"calc.py": ["add"]}
    assert lv[("a", "d")] == "high" and lv[("b", "d")] == "high"
    assert ("b", "c") in lv and lv[("b", "c")] == "file"
    assert p["no_scope"] == ["e"] and p["no_first_line"] == ["d", "e"]
    assert p["tickets"][2]["files"] == ["calc.py", "x.py"]
    assert batch.plan_lines(p)[0].startswith("겹침 6쌍(high 4)")


def test_plan_no_overlap_and_backslash():
    p = batch.plan([T("a", "대상: scripts\\a.py · f()"), T("b", files=["./scripts/b.py"])])
    assert p["overlaps"] == [] and p["high"] == 0
    assert p["tickets"][0]["files"] == ["scripts/a.py"] and p["tickets"][1]["files"] == ["scripts/b.py"]


@pytest.fixture()
def repo(tmp_path):
    r = tmp_path / "r"
    r.mkdir()

    def git(*a):
        return subprocess.run(["git", *a], cwd=r, check=True, capture_output=True).stdout.decode()
    git("init", "-q")
    git("config", "user.email", "t@example.invalid")
    git("config", "user.name", "t")
    git("config", "core.autocrlf", "false")
    (r / "calc.py").write_bytes(CALC.encode())
    git("add", "-A")
    git("commit", "-q", "-m", "init")
    return r, git("rev-parse", "HEAD").strip()


def _diff(repo, new_src, path="calc.py"):
    """기준 파일을 new_src 로 바꾼 diff 를 만들고 되돌린다."""
    p = repo / path
    old = p.read_bytes() if p.exists() else None
    p.write_bytes(new_src.encode())
    subprocess.run(["git", "add", "-N", path], cwd=repo, check=True)
    d = subprocess.run(["git", "diff"], cwd=repo, capture_output=True, check=True).stdout
    subprocess.run(["git", "reset", "-q", path], cwd=repo, check=True)
    if old is None:
        p.unlink()
    else:
        p.write_bytes(old)
    return d


def _write(out, n, tid, d, base, status="done"):
    (out / f"{n:02d}-{tid}.diff").write_bytes(d)
    (out / f"{n:02d}-{tid}.json").write_text(json.dumps({"status": status, "base_commit": base}), encoding="utf-8")


def test_apply_clean_writes_all_diff(repo, tmp_path):
    r, base = repo
    out = tmp_path / "out"
    out.mkdir()
    _write(out, 1, "sub", _diff(r, CALC.replace("return a + b\n", "return a - b\n").replace(
        "def add(a, b):\n    return a - b", "def add(a, b):\n    return a + b")), base)
    _write(out, 2, "new", _diff(r, "X = 1\n", "x.py"), base)
    _write(out, 3, "fail", b"garbage", base, status="tests_failed")   # done 이 아니면 보지 않는다
    chk = batch.check_dir(out, r)
    g = chk["groups"][0]
    assert [x["status"] for x in g["results"]] == ["ok", "ok"]
    alld = (out / "all.diff").read_bytes()
    assert b"return a - b" in alld and b"x.py" in alld and b"\r\n" not in alld
    assert subprocess.run(["git", "apply", "--check", "-"], cwd=r, input=alld).returncode == 0
    assert not (out / "_apply").exists()
    assert len(subprocess.run(["git", "worktree", "list"], cwd=r, capture_output=True, text=True).stdout.splitlines()) == 1
    assert json.loads((out / "apply.json").read_text(encoding="utf-8"))[0]["all_diff"]


def test_apply_conflict_named(repo, tmp_path):
    r, base = repo
    out = tmp_path / "out"
    out.mkdir()
    _write(out, 1, "a", _diff(r, CALC.replace("def sub(a, b):\n    return a + b", "def sub(a, b):\n    return a - b")), base)
    _write(out, 2, "b", _diff(r, CALC.replace("def sub(a, b):\n    return a + b", "def sub(a, b):\n    return b - a")), base)
    _write(out, 3, "c", _diff(r, "Y = 2\n", "y.py"), base)
    g = batch.check_dir(out, r)["groups"][0]
    assert [x["status"] for x in g["results"]] == ["ok", "conflict", "ok"]
    assert g["results"][1]["ticket"] == "02-b" and g["results"][1]["error"]
    assert g["all_diff"] is None and not (out / "all.diff").exists()
    assert any("충돌 02-b" in ln for ln in batch.apply_lines({"groups": [g]}))
