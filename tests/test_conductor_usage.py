"""지휘자 세션 기록 요약(scripts/bench/conductor_usage.py) 단위 테스트 — 가짜 JSONL, 모델 · API 없음 (12-03)."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "bench"))
import conductor_usage as cu  # noqa: E402


def _a(mid, usage, *tools):
    return json.dumps({"type": "assistant", "message": {"id": mid, "usage": usage, "content": [
        {"type": "tool_use", "id": f"{mid}-{i}", "name": n} for i, n in enumerate(tools)]}})


LINES = [
    json.dumps({"type": "system", "subtype": "init"}),
    _a("m1", {"input_tokens": 10, "cache_creation_input_tokens": 1000, "cache_read_input_tokens": 0, "output_tokens": 5},
       "mcp__strata-worker__code_index"),
    _a("m1", {"input_tokens": 10, "cache_creation_input_tokens": 1000, "cache_read_input_tokens": 0, "output_tokens": 7}),
    _a("m2", {"input_tokens": 3, "cache_creation_input_tokens": 50, "cache_read_input_tokens": 1000, "output_tokens": 20},
       "mcp__strata-worker__delegate_code_task"),
    json.dumps({"type": "user", "message": {"content": [{"type": "tool_result"}]}}),
    _a("m3", {"input_tokens": 2, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 1050, "output_tokens": 9},
       "Edit", "Read", "mcp__strata-worker__delegate_code_task"),
    "not json",
    json.dumps({"type": "result", "is_error": False, "num_turns": 3, "duration_ms": 1234, "total_cost_usd": 0.01,
                "usage": {"input_tokens": 15, "cache_creation_input_tokens": 1050, "cache_read_input_tokens": 2050,
                          "output_tokens": 36}}),
]


def test_summarize_counts_requests_tokens_and_rework():
    s = cu.summarize(LINES)
    assert s["requests"] == 3                                   # m1 은 두 줄이지만 요청 하나
    assert (s["in_uncached"], s["cache_write"], s["cache_read"], s["out"]) == (15, 1050, 2050, 36)
    assert (s["res_in_uncached"], s["res_cache_read"], s["res_out"]) == (15, 2050, 36)
    assert s["code_index_calls"] == 1 and s["delegate_calls"] == 2 and s["edits_after_delegate"] == 1
    assert s["bad_lines"] == 1 and s["num_turns"] == 3 and s["is_error"] is False


def test_cli_appends_tsv(tmp_path):
    j = tmp_path / "C1-t1-r1.jsonl"
    j.write_text("\n".join(LINES), encoding="utf-8")
    tsv = tmp_path / "ab.tsv"
    for _ in range(2):
        p = subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "bench" / "conductor_usage.py"), str(j),
                            "--arm", "C1", "--task", "t1", "--rep", "1", "--tsv", str(tsv)], capture_output=True, text=True)
        assert p.returncode == 0, p.stderr
    rows = tsv.read_text(encoding="utf-8").splitlines()
    assert rows[0].split("\t") == cu.COLUMNS and len(rows) == 3 and rows[1].split("\t")[:5] == ["C1-t1-r1", "C1", "t1", "1", "3"]
