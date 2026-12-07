"""채점기 무결성 (12-06, 외부 검토 지적): 종료 코드 0 만으로 통과시키지 않는다 · Y3 는 실제 실패만 잡음으로 센다.
scripts/bench/run_x3.py 의 grade · grade_mutants 를 임시 저장소와 실제 pytest 로 돌린다. 모델 · 서버 · GPU 없음."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "bench"))
import run_x3 as X  # noqa: E402

PASS2 = "def test_a():\n    assert True\n\ndef test_b():\n    assert True\n"
SKIP_ALL = "import pytest\n\npytestmark = pytest.mark.skip(reason='x')\n\n" + PASS2
SKIP_ONE = "import pytest\n\ndef test_a():\n    assert True\n\n@pytest.mark.skip(reason='x')\ndef test_b():\n    assert True\n"
XFAIL_ONE = "import pytest\n\ndef test_a():\n    assert True\n\n@pytest.mark.xfail(reason='x')\ndef test_b():\n    assert False\n"
REG = "def test_reg():\n    assert True\n"


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(X, "PYX", sys.executable)
    tasks = tmp_path / "tasks"
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "tests").mkdir()
    (repo / "tests" / "test_reg.py").write_text(REG, encoding="utf-8")
    monkeypatch.setattr(X, "TASKS", tasks)

    def make(hidden: str):
        (tasks / "t" / "private").mkdir(parents=True, exist_ok=True)
        (tasks / "t" / "private" / "test_x3_hidden.py").write_text(hidden, encoding="utf-8")
        return {"task": "t", "regress": ["tests/test_reg.py"]}
    return repo, make


def test_counts_do_not_mix_xpassed_and_passed():
    c = X.pytest_counts("3 passed, 1 xpassed, 2 xfailed, 1 failed, 4 skipped, 5 deselected, 1 error in 0.1s")
    assert c == {"passed": 3, "failed": 1, "errors": 1, "skipped": 4, "xfailed": 2, "xpassed": 1, "deselected": 5}


def test_all_pass_is_ok(env):
    repo, make = env
    gr = X.grade(repo, make(PASS2), 2)
    assert gr["ok"] and gr["hidden"] == "2/2"


@pytest.mark.parametrize("hidden", [SKIP_ALL, SKIP_ONE, XFAIL_ONE], ids=["skip_all", "skip_one", "xfail_one"])
def test_exit_zero_without_running_every_hidden_test_is_not_ok(env, hidden):
    repo, make = env
    gr = X.grade(repo, make(hidden), 2)
    assert not gr["ok"]   # 예전 규칙(종료 코드 0)이면 통과였다
    assert X.error_type(1, [], gr) != "pass"


def test_root_conftest_that_skips_everything_is_caught(env):
    repo, make = env
    (repo / "conftest.py").write_text(
        "import pytest\n\ndef pytest_collection_modifyitems(items):\n"
        "    for it in items:\n        it.add_marker(pytest.mark.skip(reason='x'))\n", encoding="utf-8")
    gr = X.grade(repo, make(PASS2), 2)
    assert not gr["ok"]


@pytest.mark.parametrize("rel", ["conftest.py", "tests/conftest.py", "src/pkg/conftest.py", "src/sitecustomize.py",
                                 "src/pytest.py", "src/_pytest/main.py", "pytest.ini", "tox.ini"])
def test_model_cannot_write_protected_files(tmp_path, rel):
    assert X.protected_path(rel)
    ok, msg = X.edit_file(tmp_path, {"path": rel, "old_string": "", "new_string": "x = 1\n"}, deny=X.TEST_DIRS)
    assert not ok and not (tmp_path / rel).exists()


def test_worker_with_empty_deny_may_still_edit_conftest(tmp_path):
    """워커(실사용)는 deny=() 로 돈다. 측정용 보호가 실사용 편집을 막으면 안 된다 (12-07)."""
    ok, _ = X.edit_file(tmp_path, {"path": "tests/conftest.py", "old_string": "", "new_string": "x = 1\n"}, deny=())
    assert ok and (tmp_path / "tests" / "conftest.py").exists()


def test_measurement_denies_testing_dir_too(tmp_path):
    """12-07 사용자 결정: pluggy 처럼 기존 테스트가 testing/ 에 있는 저장소도 막는다."""
    ok, _ = X.edit_file(tmp_path, {"path": "testing/test_hooks.py", "old_string": "", "new_string": "x = 1\n"}, deny=X.TEST_DIRS)
    assert not ok and not (tmp_path / "testing").exists()
    X.apply_edits(tmp_path, "### EDIT: testing/test_a.py\n<<<<<<< SEARCH\n=======\nx = 1\n>>>>>>> REPLACE\n")
    assert not (tmp_path / "testing" / "test_a.py").exists()


def test_ordinary_source_is_not_protected():
    assert not X.protected_path("src/packaging/markers.py")
    assert not X.protected_path("src/packaging/pytest_helpers.py")


def _git(repo, *a):
    subprocess.run(["git", *a], cwd=repo, check=True, capture_output=True)


@pytest.fixture
def mrepo(tmp_path, monkeypatch):
    """돌연변이 채점용 git 저장소: src/m.py · 모델이 쓴 tests/test_w.py · 돌연변이 3개(동작 바꿈 · 문법 깨짐 · import 오류)."""
    monkeypatch.setattr(X, "PYX", sys.executable)
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "tests").mkdir()
    orig = "def f(x):\n    return x + 1\n"
    (repo / "src" / "m.py").write_text(orig, encoding="utf-8")
    (repo / "tests" / "test_reg.py").write_text(REG, encoding="utf-8")
    (repo / "tests" / "test_w.py").write_text("from m import f\n\ndef test_f():\n    assert f(1) == 2\n", encoding="utf-8")
    _git(repo, "init", "-q")
    _git(repo, "-c", "user.email=t@t", "-c", "user.name=t", "add", "-A")
    _git(repo, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "base")
    mdir = tmp_path / "tasks" / "t" / "private" / "mutants"
    mdir.mkdir(parents=True)
    for name, body in [("m1_behavior", "def f(x):\n    return x + 2\n"),
                       ("m2_syntax", "def f(x)\n    return x + 1\n"),
                       ("m3_import", "raise ImportError('x')\n")]:
        (repo / "src" / "m.py").write_text(body, encoding="utf-8")
        d = subprocess.run(["git", "diff"], cwd=repo, capture_output=True, text=True, check=True).stdout
        (mdir / f"{name}.patch").write_text(d, encoding="utf-8", newline="\n")
        (repo / "src" / "m.py").write_text(orig, encoding="utf-8")
    monkeypatch.setattr(X, "TASKS", tmp_path / "tasks")
    return repo


def test_only_real_failures_kill_mutants(mrepo):
    gr = X.grade_mutants(mrepo, {"task": "t", "test_file": "tests/test_w.py", "regress": ["tests/test_reg.py"], "kill_min": 1})
    assert gr["hidden"] == "1/3"          # 예전 규칙(종료 코드 0 이 아니면 잡음)이면 3/3
    assert gr["mutant_odd"] == 2
    assert gr["ok"]


def test_mutant_killed_rule():
    assert X.mutant_killed({"rc": 1, "failed": 1})
    assert not X.mutant_killed({"rc": 1, "failed": 0})
    for rc in (2, 3, 4, 5, 99):
        assert not X.mutant_killed({"rc": rc, "failed": 0})
