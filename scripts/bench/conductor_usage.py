"""지휘자 세션 기록 한 개를 A/B 기록 한 줄로 (docs/conductor-index-ab-20261203.md). 모델 · API 를 부르지 않는다.

입력: `claude -p ... --output-format stream-json --verbose` 의 출력(JSONL). 줄 형식은 측정 전에 한 번 눈으로 확인한다.
    python scripts/bench/conductor_usage.py runs/C1-t1-r1.jsonl --arm C1 --task t1 --rep 1 --tsv work/stage/conductor-ab.tsv

요청 수 = assistant 메시지 id 개수(같은 id 가 블록마다 여러 줄로 와도 한 번). 토큰은 요청별 usage 의 합과 result 줄의 usage 를
둘 다 적는다(캐시 쓰기 · 캐시 읽기 · 캐시 아닌 입력을 나눔). 지휘자 재작업 = 첫 위임 뒤 지휘자가 직접 고친 횟수(Edit · Write 류)와 재위임 수.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
USAGE_KEYS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
COLUMNS = ["run_id", "arm", "task", "rep", "requests", "in_uncached", "cache_write", "cache_read", "out",
           "res_in_uncached", "res_cache_write", "res_cache_read", "res_out", "cost_usd", "num_turns", "duration_ms",
           "code_index_calls", "delegate_calls", "edits_after_delegate", "is_error", "bad_lines"]


def summarize(lines) -> dict:
    usage: dict[str, dict] = {}
    seen_tools: set[str] = set()
    tools: list[str] = []
    result, bad = {}, 0
    for ln in lines:
        ln = ln.strip()
        if not ln:
            continue
        try:
            o = json.loads(ln)
        except json.JSONDecodeError:
            bad += 1
            continue
        if o.get("type") == "assistant":
            m = o.get("message") or {}
            mid = m.get("id") or f"_anon{len(usage)}"
            if m.get("usage"):
                usage[mid] = m["usage"]          # 같은 id 의 마지막 usage
            else:
                usage.setdefault(mid, {})
            for c in m.get("content") or []:
                if c.get("type") == "tool_use" and c.get("id") not in seen_tools:
                    seen_tools.add(c.get("id"))
                    tools.append(c.get("name", ""))
        elif o.get("type") == "result":
            result = o
    tot = {k: sum(int(u.get(k) or 0) for u in usage.values()) for k in USAGE_KEYS}
    ru = result.get("usage") or {}
    first = next((i for i, t in enumerate(tools) if t.endswith("delegate_code_task")), None)
    return {"requests": len(usage), "in_uncached": tot["input_tokens"], "cache_write": tot["cache_creation_input_tokens"],
            "cache_read": tot["cache_read_input_tokens"], "out": tot["output_tokens"],
            "res_in_uncached": ru.get("input_tokens"), "res_cache_write": ru.get("cache_creation_input_tokens"),
            "res_cache_read": ru.get("cache_read_input_tokens"), "res_out": ru.get("output_tokens"),
            "cost_usd": result.get("total_cost_usd"), "num_turns": result.get("num_turns"),
            "duration_ms": result.get("duration_ms"), "is_error": result.get("is_error"),
            "code_index_calls": sum(t.endswith("code_index") for t in tools),
            "delegate_calls": sum(t.endswith("delegate_code_task") for t in tools),
            "edits_after_delegate": 0 if first is None else sum(t in EDIT_TOOLS for t in tools[first + 1:]),
            "bad_lines": bad}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("jsonl")
    ap.add_argument("--arm", required=True, help="C0(code_index 없음) · C1(있음)")
    ap.add_argument("--task", required=True)
    ap.add_argument("--rep", required=True)
    ap.add_argument("--tsv", help="이 TSV 에 한 줄 덧붙인다(없으면 머리줄부터)")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    row = {"run_id": Path(a.jsonl).stem, "arm": a.arm, "task": a.task, "rep": a.rep,
           **summarize(Path(a.jsonl).read_text(encoding="utf-8").splitlines())}
    print(json.dumps(row, ensure_ascii=False))
    if a.tsv:
        p = Path(a.tsv)
        new = not p.exists()
        with p.open("a", encoding="utf-8", newline="") as fh:
            if new:
                fh.write("\t".join(COLUMNS) + "\n")
            fh.write("\t".join("" if row.get(c) is None else str(row.get(c)) for c in COLUMNS) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
