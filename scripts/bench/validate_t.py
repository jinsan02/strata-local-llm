"""T 세트 검증 (CPU) — run_x3 의 실제 함수(fresh_copy · grade_mutants)로 과제마다 확인한다.
V1 setup 사본에서 회귀 테스트 통과  V2 참조 테스트: 원본 통과 · 돌연변이 전부 '실제 실패'(종료 코드 1)로 잡음 · 통과 판정
V3 약한 테스트(import 와 자명한 단언 하나)는 기준 미달  V4 빈 테스트 파일은 통과 아님  V5 두 번 돌려 같은 결과
결과는 configs/eval/t-set/validation.json.   python scripts/bench/validate_t.py [과제 ...]"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_x3 as X  # noqa: E402

X.TASKS = X.TASK_SETS["t"]
WEAK = {"packaging": "import packaging.utils\nimport packaging.version\n\n\ndef test_weak():\n    assert packaging.version.Version('1.0') == packaging.version.Version('1')\n",
        "flask": "import flask\n\n\ndef test_weak():\n    assert flask.Flask('x').name == 'x'\n"}


def rm(p):
    subprocess.run(["cmd", "/c", "rmdir", "/s", "/q", str(p)], capture_output=True)


def check(task: str) -> dict:
    tcfg = json.loads((X.TASKS / task / "task.json").read_text(encoding="utf-8"))
    X.use_repo(tcfg["repo"])
    X.WRITE_ALLOW = set(tcfg["write_allow"])
    setup = X.TASKS / task / tcfg["setup_patch"]
    tf = tcfg["test_file"]
    res = {}
    root = X.fresh_copy(f"tval-{task}", setup)
    reg = X.run_pytest(root, tcfg["regress"])
    res["V1_regress"] = reg["rc"] == 0 and reg["passed"] > 0
    res["regress"] = f"{reg['passed']} passed, {reg['failed']} failed, {reg['errors']} errors"
    (root / tf).write_bytes((X.TASKS / task / tcfg["ref_test"]).read_bytes())
    runs = []
    for _ in range(2):
        g = X.grade_mutants(root, tcfg)
        runs.append((g["ok"], g["hidden"], g["mutant_odd"]))
    n = len(list((X.TASKS / task / "private" / "mutants").glob("*.patch")))
    res["V2_ref"] = runs[0][0] and runs[0][1] == f"{n}/{n}" and runs[0][2] == 0
    res["ref"] = f"{runs[0][1]} odd {runs[0][2]}"
    res["V5_repeat"] = runs[0] == runs[1]
    if not res["V2_ref"]:
        res["ref_detail"] = [ln for ln in g["log_full"].splitlines() if ":" in ln][:14]
    (root / tf).write_text(WEAK[tcfg["repo"]], encoding="utf-8")
    w = X.grade_mutants(root, tcfg)
    res["V3_weak"] = not w["ok"]
    res["weak"] = w["hidden"]
    (root / tf).write_text("", encoding="utf-8")
    e = X.grade_mutants(root, tcfg)
    res["V4_empty"] = not e["ok"]
    rm(root)
    res["ok"] = all(v for k, v in res.items() if k.startswith("V"))
    return res


def main():
    tasks = sys.argv[1:] or sorted(p.name for p in X.TASKS.iterdir() if (p / "task.json").is_file())
    out = {t: check(t) for t in tasks}
    for t, r in out.items():
        print(t, json.dumps(r, ensure_ascii=False))
    if not sys.argv[1:]:
        (X.TASKS / "validation.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0 if all(r["ok"] for r in out.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
