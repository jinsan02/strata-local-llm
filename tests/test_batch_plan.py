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
    assert batch.plan_lines(p)[0].startswith("겹침 6쌍(high 4 · 판정 보류 0 · 인접 0)")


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


SUB_MINUS = CALC.replace("def sub(a, b):\n    return a + b", "def sub(a, b):\n    return a - b")
SUB_SWAP = CALC.replace("def sub(a, b):\n    return a + b", "def sub(a, b):\n    return b - a")
BATCH = ROOT / "scripts" / "worker" / "batch.py"


def _clean(r):
    return subprocess.run(["git", "status", "--porcelain"], cwd=r, capture_output=True, text=True).stdout == ""


def _good_batch(r, base, out):
    out.mkdir()
    _write(out, 1, "sub", _diff(r, SUB_MINUS), base)
    _write(out, 2, "new", _diff(r, "X = 1\n", "x.py"), base)
    _write(out, 3, "fail", b"garbage", base, status="tests_failed")   # done 이 아니면 보지 않는다
    return out


def _cli(out, r):
    """--check-dir 진입점. repo 는 json 의 repo 칸으로 넘긴다(기본은 이 저장소라)."""
    for j in out.glob("[0-9][0-9]-*.json"):
        d = json.loads(j.read_text(encoding="utf-8"))
        d["repo"] = str(r)
        j.write_text(json.dumps(d), encoding="utf-8")
    return subprocess.run([sys.executable, "-I", str(BATCH), "--check-dir", str(out)], capture_output=True,
                          text=True, encoding="utf-8")


def test_apply_clean_writes_all_diff(repo, tmp_path):
    r, base = repo
    out = _good_batch(r, base, tmp_path / "out")
    chk = batch.check_dir(out, r)
    assert chk["ok"] and chk["tickets"] == 2 and chk["reasons"] == []
    assert [x["status"] for x in chk["groups"][0]["results"]] == ["ok", "ok"]
    alld = (out / "all.diff").read_bytes()
    assert b"return a - b" in alld and b"x.py" in alld and b"\r\n" not in alld   # LF 그대로
    assert subprocess.run(["git", "apply", "--check", "-"], cwd=r, input=alld).returncode == 0
    assert not (out / "_apply").exists() and not list(out.glob("all.diff.part-*"))
    assert len(subprocess.run(["git", "worktree", "list"], cwd=r, capture_output=True, text=True).stdout.splitlines()) == 1
    assert json.loads((out / "apply.json").read_text(encoding="utf-8"))["all_diff"]
    assert _clean(r)   # 점검은 원래 작업 트리에 패치를 적용하지 않는다


def test_apply_conflict_named(repo, tmp_path):
    r, base = repo
    out = tmp_path / "out"
    out.mkdir()
    _write(out, 1, "a", _diff(r, SUB_MINUS), base)
    _write(out, 2, "b", _diff(r, SUB_SWAP), base)
    _write(out, 3, "c", _diff(r, "Y = 2\n", "y.py"), base)
    chk = batch.check_dir(out, r)
    g = chk["groups"][0]
    assert [x["status"] for x in g["results"]] == ["ok", "conflict", "ok"]
    assert g["results"][1]["ticket"] == "02-b" and g["results"][1]["error"]
    assert not chk["ok"] and chk["all_diff"] is None and not (out / "all.diff").exists()
    assert any("conflict 02-b" in ln for ln in batch.apply_lines(chk))


@pytest.mark.parametrize("breakage", ["delete", "empty", "conflict"])
def test_recheck_invalidates_previous_all_diff(repo, tmp_path, breakage):
    """정상 합본 → 원본 diff 삭제 · 비움 · 충돌로 바꿈 → 재검사: 실패 코드 · 티켓 원인 · 합본 없음."""
    r, base = repo
    out = _good_batch(r, base, tmp_path / "out")
    assert batch.check_dir(out, r)["ok"] and (out / "all.diff").exists()
    d1 = out / "01-sub.diff"
    if breakage == "delete":
        d1.unlink()
    elif breakage == "empty":
        d1.write_bytes(b"")
    else:   # 02 가 01 과 같은 줄을 다르게 고친 것으로 바뀜
        (out / "02-new.diff").write_bytes(_diff(r, SUB_SWAP))
    p = _cli(out, r)
    assert p.returncode == 1, p.stdout + p.stderr
    chk = json.loads(p.stdout)
    want = {"delete": ("01-sub", "missing"), "empty": ("01-sub", "empty"), "conflict": ("02-new", "conflict")}[breakage]
    assert any(x["ticket"] == want[0] and x["status"] == want[1] for g in chk["groups"] for x in g["results"])
    assert any(r_.startswith(f"{want[0]}: {want[1]}") for r_ in chk["reasons"])
    assert chk["invalidated_previous"] and not chk["ok"] and chk["all_diff"] is None
    assert not (out / "all.diff").exists() and not list(out.glob("all.diff.part-*"))
    assert json.loads((out / "apply.json").read_text(encoding="utf-8"))["ok"] is False
    assert _clean(r)


def test_cli_ok_exit_zero(repo, tmp_path):
    r, base = repo
    out = _good_batch(r, base, tmp_path / "out")
    p = _cli(out, r)
    assert p.returncode == 0, p.stdout + p.stderr
    assert json.loads(p.stdout)["ok"] and (out / "all.diff").exists()


def test_different_bases_no_all_diff(repo, tmp_path):
    r, base = repo
    (r / "z.py").write_text("Z = 0\n", encoding="utf-8")
    subprocess.run(["git", "add", "z.py"], cwd=r, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "z"], cwd=r, check=True)
    base2 = subprocess.run(["git", "rev-parse", "HEAD"], cwd=r, capture_output=True, text=True).stdout.strip()
    out = tmp_path / "out"
    out.mkdir()
    (out / "all.diff").write_bytes(b"stale")          # 지난 합본이 남아 있던 상황
    _write(out, 1, "a", _diff(r, SUB_MINUS), base)
    _write(out, 2, "b", _diff(r, "Y = 2\n", "y.py"), base2)
    chk = batch.check_dir(out, r)
    assert all(x["status"] == "ok" for g in chk["groups"] for x in g["results"])   # 각각은 들어간다
    assert not chk["ok"] and any("2개" in x for x in chk["reasons"])
    assert chk["invalidated_previous"] and not (out / "all.diff").exists()


def test_git_failure_unknown_base(repo, tmp_path):
    r, _ = repo
    out = tmp_path / "out"
    out.mkdir()
    _write(out, 1, "a", _diff(r, SUB_MINUS), "0" * 40)
    chk = batch.check_dir(out, r)
    assert not chk["ok"] and chk["groups"][0].get("error", "").startswith("worktree add")
    assert not (out / "all.diff").exists()


def test_done_zero(repo, tmp_path):
    r, base = repo
    out = tmp_path / "out"
    out.mkdir()
    (out / "all.diff").write_bytes(b"stale")
    _write(out, 1, "x", b"", base, status="no_change")
    chk = batch.check_dir(out, r)
    assert chk["ok"] and chk["tickets"] == 0 and chk["all_diff"] is None and chk["note"]
    assert not (out / "all.diff").exists()


def test_cli_missing_dir(tmp_path):
    p = subprocess.run([sys.executable, "-I", str(BATCH), "--check-dir", str(tmp_path / "nope")],
                       capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 1 and "배치 폴더 없음" in p.stdout


# ── 12-03 배치 겹침도 함수 ID 로 (docs/batch-plan-20261202.md 6절) ──
S_ONE = "class A:\n    def work(self):\n        return 1\n\n\ndef helper():\n    return 0\n"
S_TWO = S_ONE + "\n\nclass B:\n    def work(self):\n        return 2\n"


def _commit(r, name, src):
    (r / name).write_bytes(src.encode())
    subprocess.run(["git", "add", name], cwd=r, check=True)
    subprocess.run(["git", "commit", "-q", "-m", name], cwd=r, check=True)
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=r, capture_output=True, text=True).stdout.strip()


def _t(r, tid, first, **kw):
    return {"id": tid, "repo": str(r), "task": first + "\n고친다.", **kw}


def test_qualified_and_short_name_same_function_is_high(repo):
    r, _ = repo
    _commit(r, "s.py", S_ONE)
    p = batch.plan([_t(r, "q", "대상: s.py · A.work()"), _t(r, "u", "대상: s.py · work()")])
    x = p["overlaps"][0]
    assert x["level"] == "high" and x["same_symbols"] == {"s.py": ["A.work"]} and p["high"] == 1


def test_ambiguous_short_name_is_hold_not_clear(repo):
    r, _ = repo
    _commit(r, "s.py", S_TWO)
    p = batch.plan([_t(r, "q", "대상: s.py · A.work()"), _t(r, "u", "대상: s.py · work()"),
                    _t(r, "b", "대상: s.py · B.work()"), _t(r, "h", "대상: s.py · helper()")])
    lv = {(x["a"], x["b"]): x["level"] for x in p["overlaps"]}
    assert lv[("q", "u")] == "hold" and lv[("u", "b")] == "hold"      # 'work' 는 A.work · B.work 둘 다일 수 있다
    assert lv[("q", "b")] == "file"                                    # 같은 기준 커밋에서 확인된, 떨어진 다른 함수
    assert lv[("q", "h")] == "near" and lv[("u", "h")] == "near"      # 12-04: A.work 와 helper 사이 2줄(후보도 본다)
    assert p["high"] == 0 and p["hold"] == 2
    assert any("[hold] q ↔ u" in ln and "후보가 여럿" in ln for ln in batch.plan_lines(p))


def test_read_only_files_do_not_overlap(repo):
    r, _ = repo
    p = batch.plan([_t(r, "a", "대상: calc.py · add()", files=["calc.py", "common.py"]),
                    _t(r, "b", "대상: x.py · f()", files=["x.py", "common.py"])])
    assert p["overlaps"] == [] and p["tickets"][0]["read_only"] == ["common.py"]


def test_different_base_commits_hold(repo):
    r, base = repo
    head = _commit(r, "s.py", S_TWO)
    p = batch.plan([_t(r, "a", "대상: s.py · A.work()", ref=head), _t(r, "b", "대상: s.py · B.work()", ref=head),
                    _t(r, "c", "대상: calc.py · add()", ref=base), _t(r, "d", "대상: calc.py · sub()", ref=head)])
    lv = {(x["a"], x["b"]): x["level"] for x in p["overlaps"]}
    assert lv[("a", "b")] == "file" and lv[("c", "d")] == "hold"
    assert "기준 커밋이 달라" in p["overlaps"][1]["held"]["calc.py"][0]


def test_cli_plan_strict_exit_codes(repo, tmp_path):
    r, _ = repo
    _commit(r, "s.py", S_TWO)
    tk = tmp_path / "t.json"
    tk.write_text(json.dumps([_t(r, "q", "대상: s.py · A.work()"), _t(r, "u", "대상: s.py · work()")]), encoding="utf-8")
    p = subprocess.run([sys.executable, "-I", str(BATCH), str(tk), "--plan", "--strict"], capture_output=True, text=True,
                       encoding="utf-8")
    assert p.returncode == 0 and json.loads(p.stdout)["hold"] == 1          # 보류는 --strict 로 막지 않는다
    tk.write_text(json.dumps([_t(r, "q", "대상: s.py · A.work()"), _t(r, "q2", "대상: s.py · A.work(), helper()")]),
                  encoding="utf-8")
    p = subprocess.run([sys.executable, "-I", str(BATCH), str(tk), "--plan", "--strict"], capture_output=True, text=True,
                       encoding="utf-8")
    assert p.returncode == 2 and json.loads(p.stdout)["high"] == 1


# ── 12-04 인접 함수 (docs/batch-plan-20261202.md 8절) ──
S_NEAR = ("class Item:\n    def total(self):\n        return 1\n\n    def label(self):\n        return 'x'\n\n\n"
          "def a():\n    return 1\n\n\n\n\n\ndef far():\n    return 2\n")


def test_adjacent_functions_are_near_not_file(repo):
    r, _ = repo
    _commit(r, "n.py", S_NEAR)
    p = batch.plan([_t(r, "t", "대상: n.py · Item.total()"), _t(r, "l", "대상: n.py · Item.label()"),
                    _t(r, "f", "대상: n.py · far()"), _t(r, "a", "대상: n.py · a()"), _t(r, "new", "대상: n.py · fresh()")])
    lv = {(x["a"], x["b"]): x for x in p["overlaps"]}
    assert lv[("t", "l")]["level"] == "near" and lv[("t", "l")]["near"] == {"n.py": ["Item.total ↔ Item.label 사이 1줄"]}
    assert lv[("l", "a")]["level"] == "near"                       # 메서드 끝과 다음 함수 사이 2줄
    assert lv[("f", "a")]["level"] == "file"                       # 사이 5줄 > NEAR_GAP(3)
    assert lv[("t", "f")]["level"] == "file" and "near" not in lv[("t", "f")]
    assert lv[("a", "new")]["level"] == "file"                     # 새 함수는 위치를 몰라 인접으로 치지 않는다
    assert p["near"] == 2 and p["high"] == 0
    lines = batch.plan_lines(p)
    assert lines[0].startswith("겹침 10쌍(high 0 · 판정 보류 0 · 인접 2)")
    assert any("[near] t ↔ l" in ln and "인접: Item.total ↔ Item.label 사이 1줄" in ln for ln in lines)


def test_cli_strict_does_not_block_near(repo, tmp_path):
    r, _ = repo
    _commit(r, "n.py", S_NEAR)
    tk = tmp_path / "t.json"
    tk.write_text(json.dumps([_t(r, "t", "대상: n.py · Item.total()"), _t(r, "l", "대상: n.py · Item.label()")]),
                  encoding="utf-8")
    p = subprocess.run([sys.executable, "-I", str(BATCH), str(tk), "--plan", "--strict"], capture_output=True, text=True,
                       encoding="utf-8")
    assert p.returncode == 0 and json.loads(p.stdout)["near"] == 1
