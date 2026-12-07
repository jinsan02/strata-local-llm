"""도구 기록의 edit_file 원문 보존 · 재생 (12-07). 기록만으로 편집을 그대로 되살려 사후 재채점할 수 있어야 한다.
모델 · 서버 · GPU 없음."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "bench"))
import run_x3 as X  # noqa: E402


def test_edit_log_keeps_both_strings():
    a = {"path": "src/m.py", "old_string": "x = 1\n", "new_string": "x = 2\n"}
    lg = X.edit_log_args(a)
    assert lg["old_string"] == "x = 1\n" and lg["new_string"] == "x = 2\n"
    assert lg["old_chars"] == 6 and lg["new_chars"] == 6 and lg["path"] == "src/m.py"


def test_replay_reproduces_edits_from_json_log(tmp_path):
    src = tmp_path / "a" / "src"
    src.mkdir(parents=True)
    (src / "m.py").write_text("def f():\n    return 1\n", encoding="utf-8")
    calls = [{"path": "src/m.py", "old_string": "return 1", "new_string": "return 2"},
             {"path": "src/n.py", "old_string": "", "new_string": "Y = 3\n"}]
    log = []
    for c in calls:
        ok, _ = X.edit_file(tmp_path / "a", c, ("tests",))
        log.append({"tool": "edit_file", "ok": ok, "args": X.edit_log_args(c)})
    log.append({"tool": "edit_file", "ok": False, "args": X.edit_log_args({"path": "src/m.py", "old_string": "nope", "new_string": "z"})})
    log = json.loads(json.dumps(log))   # tools_r*.json 으로 저장했다가 읽은 것과 같게

    b = tmp_path / "b" / "src"
    b.mkdir(parents=True)
    (b / "m.py").write_text("def f():\n    return 1\n", encoding="utf-8")
    done, skipped = X.replay_edits(tmp_path / "b", log)
    assert (done, skipped) == (2, 0)
    for rel in ("src/m.py", "src/n.py"):
        assert (tmp_path / "b" / rel).read_text(encoding="utf-8") == (tmp_path / "a" / rel).read_text(encoding="utf-8")


def test_old_logs_without_new_string_are_counted_not_guessed(tmp_path):
    (tmp_path / "src").mkdir()
    old_style = [{"tool": "edit_file", "ok": True, "args": {"path": "src/m.py", "old_chars": 3, "new_chars": 4, "old_string": "abc"}}]
    assert X.replay_edits(tmp_path, old_style) == (0, 1)
