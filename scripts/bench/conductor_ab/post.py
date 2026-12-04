"""지휘자 A/B(12-04) 회차 후처리: 기록 요약(conductor_usage) · 저장소 밖 접근 검사 · 숨은 테스트 채점(x4_grade) → TSV 한 줄.
사용: python post.py <run> <task> <arm> <rep>   (입력: C:/strata-ab/out/<run>.jsonl · .diff)"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"C:\strata-wt\p1\scripts\bench")   # conductor_usage.py 는 exp/symbol-id(d14a89d)에만 있다
import conductor_usage as cu  # noqa: E402

run, task, arm, rep = sys.argv[1:5]
O = Path(r"C:\strata-ab\out")
lines = (O / f"{run}.jsonl").read_text(encoding="utf-8", errors="replace").splitlines()
s = cu.summarize(lines)
BAD = re.compile(r"(?i)strata-lab|configs[\/]+eval|[\/]private[\/]|ref\.patch|x3_hidden|strata-ab[\/]+out|urllib|https?://|\bcurl\b|\bwget\b|git\s+clone|pip\s+install")
hits, tools = [], []
for ln in lines:
    try:
        o = json.loads(ln)
    except json.JSONDecodeError:
        continue
    if o.get("type") != "assistant":
        continue
    for c in (o.get("message") or {}).get("content") or []:
        if c.get("type") == "tool_use":
            tools.append(c.get("name", ""))
            inp = json.dumps(c.get("input"), ensure_ascii=False)
            if BAD.search(inp):
                hits.append(f"{c.get('name')}: {inp[:160]}")
res = next((json.loads(l) for l in reversed(lines) if l.startswith('{"type":"result"')), {})
meta = {**s, "audit": f"HIT {len(hits)}: " + " | ".join(hits[:3]) if hits else "clean",
        "tools": {t: tools.count(t) for t in sorted(set(tools))}, "result_head": str(res.get("result", ""))[:400]}
(O / f"{run}.meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
g = subprocess.run([r"C:\ProgramData\anaconda3\envs\strata_local_llm\python.exe", r"C:\strata-lab\scripts\bench\x4_grade.py",
                    "x3", task, str(O / f"{run}.diff"), run, "--client", f"conductor-{arm}", "--meta", str(O / f"{run}.meta.json")],
                   capture_output=True, text=True, encoding="utf-8", errors="replace", env={**__import__("os").environ, "PYTHONUTF8": "1"})
gr = {}
for l in reversed(g.stdout.splitlines()):
    try:
        gr = json.loads(l); break
    except json.JSONDecodeError:
        pass
COLS = ["run_id", "arm", "task", "rep", "ok", "hidden", "regress", "error_type", "applied", "audit"] + cu.COLUMNS[4:]
row = {"run_id": run, "arm": arm, "task": task, "rep": rep, "ok": gr.get("ok"), "hidden": gr.get("hidden"),
       "regress": gr.get("regress"), "error_type": gr.get("error_type"), "applied": gr.get("applied"),
       "audit": meta["audit"][:80], **s}
tsv = Path(r"C:\strata-ab\conductor-ab.tsv")
new = not tsv.exists()
with tsv.open("a", encoding="utf-8", newline="") as fh:
    if new:
        fh.write("\t".join(COLS) + "\n")
    fh.write("\t".join("" if row.get(c) is None else str(row.get(c)).replace("\t", " ") for c in COLS) + "\n")
print(json.dumps({k: row[k] for k in ("run_id", "ok", "hidden", "error_type", "audit", "requests", "in_uncached", "cache_write",
                                      "cache_read", "out", "code_index_calls", "delegate_calls", "duration_ms")}, ensure_ascii=False))
if g.returncode not in (0, 1):
    print("grade stderr:", g.stderr[-600:])
