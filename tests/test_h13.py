"""H13a · H13b (12-08): 테스트 작성 과제에만 run_tests 를 주고, 끝내기 전 쓴 테스트를 원본에서 한 번 확인한다.
가짜 모델(chat) 로 navigate_loop 를 돌린다. 서버 · GPU 없음."""
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "bench"))
import run_x3 as X  # noqa: E402

OK_TEST = "def test_ok():\n    assert 1 + 1 == 2\n"
BAD_TEST = "def test_bad():\n    assert 1 + 1 == 3\n"


@pytest.mark.parametrize("mode,grade,want", [
    ("off", "mutants", False), ("on", "hidden", True), ("on", "mutants", True),
    ("tests-only", "mutants", True), ("tests-only", "hidden", False), ("tests-only", None, False)])
def test_run_tests_mode(mode, grade, want):
    cfg = {} if grade is None else {"grade": grade}
    assert X.run_tests_mode(mode, cfg) is want


@pytest.fixture
def repo(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_reg.py").write_text(OK_TEST, encoding="utf-8")
    return tmp_path


def test_default_files_add_own_file_only_when_present(repo):
    rt = X.make_run_tests(["tests/test_reg.py"], "tests/test_new.py")
    ok, out = rt(repo, {})
    assert ok and "종료 코드 0" in out and "test_new.py" not in out
    (repo / "tests" / "test_new.py").write_text(BAD_TEST, encoding="utf-8")
    ok, out = rt(repo, {})
    assert ok and "종료 코드 1" in out and "tests/test_new.py tests/test_reg.py" in out


def _args(rt, h13b_file):
    return SimpleNamespace(max_steps=6, budget=2048, ctx=65536, timeout=60, base_url="x", run_tests_fn=rt,
                           h13b_file=h13b_file)


def _fake(replies):
    """replies: 차례로 돌려줄 (content, tool_calls) — 다 쓰면 마지막 것을 반복."""
    seen = []

    def chat(base_url, api_key, msgs, mt, timeout, tools):
        seen.append({"tools": [t["function"]["name"] for t in (tools or [])], "last": msgs[-1]["content"]})
        content, calls = replies[min(len(seen) - 1, len(replies) - 1)]
        msg = {"content": content, **({"tool_calls": calls} if calls else {})}
        return {"choices": [{"message": msg, "finish_reason": "stop"}], "usage": {"completion_tokens": 5}}, 1.0
    return chat, seen


def _loop(repo, rt, h13b_file, replies):
    chat, seen = _fake(replies)
    msgs = [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}]
    r = X.navigate_loop(repo, msgs, _args(rt, h13b_file), "k", deny=(), chat=chat, counter=lambda m, t: 100)
    return r, seen, msgs


def test_h13b_off_finishes_at_once(repo):
    r, seen, _ = _loop(repo, X.make_run_tests(["tests/test_reg.py"], "tests/test_new.py"), None, [("끝", None)])
    assert len(seen) == 1 and r["h13b"]["state"] == "off" and r["final"] == "끝"
    assert "run_tests" in seen[0]["tools"]


def test_h13b_no_run_tests_tool_no_check(repo):
    r, seen, _ = _loop(repo, None, "tests/test_new.py", [("끝", None)])
    assert len(seen) == 1 and r["h13b"]["state"] == "off" and "run_tests" not in seen[0]["tools"]


def test_h13b_missing_file_gets_one_retry(repo):
    r, seen, _ = _loop(repo, X.make_run_tests(["tests/test_reg.py"], "tests/test_new.py"), "tests/test_new.py",
                       [("끝", None)])
    assert r["h13b"]["state"] == "retry" and r["h13b"]["result"] is None
    assert len(seen) == 2 and "tests/test_new.py 이 없다" in seen[1]["last"]   # 두 번째 끝내기는 다시 확인하지 않는다
    assert r["final"] == "끝"


def test_h13b_failing_test_then_fixed(repo):
    tf = "tests/test_new.py"
    (repo / "tests" / "test_new.py").write_text(BAD_TEST, encoding="utf-8")
    replies = [("끝", None), ("", [{"id": "c2", "function": {"name": "edit_file", "arguments":
               '{"path": "tests/test_new.py", "old_string": "== 3", "new_string": "== 2"}'}}]), ("고침", None)]
    r, seen, _ = _loop(repo, X.make_run_tests(["tests/test_reg.py"], tf), tf, replies)
    assert r["h13b"]["state"] == "retry" and r["h13b"]["result"] == 1
    assert "종료 코드 1" in seen[1]["last"] and r["edit_ok"] == 1 and r["final"] == "고침"
    assert (repo / tf).read_text(encoding="utf-8") == BAD_TEST.replace("== 3", "== 2")


def test_h13b_passing_test_finishes(repo):
    (repo / "tests" / "test_new.py").write_text(OK_TEST, encoding="utf-8")
    r, seen, _ = _loop(repo, X.make_run_tests(["tests/test_reg.py"], "tests/test_new.py"), "tests/test_new.py",
                       [("끝", None)])
    assert r["h13b"] == {"state": "checked", "step": 0, "result": 0} and len(seen) == 1
