"""H15 학습 세트 검증 (CPU) — Y · T 검증기를 그대로 쓴다.
숨은 테스트 과제: 버그판에서 숨은 테스트 실패 · 참조 패치로 통과(validate_y.validate).
테스트 작성 과제: 참조 테스트가 돌연변이를 다 잡고 약한 · 빈 테스트는 미달(validate_t.check).
결과: configs/eval/h15-train/validation.json

    python scripts/bench/validate_h15.py [과제 ...]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_x3 as X  # noqa: E402
import validate_t  # noqa: E402
import validate_y  # noqa: E402
from validate_def import measuring  # noqa: E402

SET = X.TASK_SETS["h15"]
NL = "\n"


def main() -> int:
    busy = measuring()
    if busy:
        print(f"측정 중이라 돌리지 않는다: {busy}")
        return 2
    X.TASKS = SET
    validate_y.YSET = SET
    tasks = sys.argv[1:] or sorted(p.name for p in SET.iterdir() if (p / "task.json").is_file())
    vp = SET / "validation.json"
    val = json.loads(vp.read_text(encoding="utf-8")) if vp.is_file() else {}
    for t in tasks:
        tcfg = json.loads((SET / t / "task.json").read_text(encoding="utf-8"))
        r = validate_t.check(t) if tcfg.get("grade") == "mutants" else validate_y.validate(t)
        X.TASKS = SET
        val[t] = r
        print(t, "ok" if r["ok"] else "NG", json.dumps({k: v for k, v in r.items() if k != "ref_detail"}, ensure_ascii=False)[:300], flush=True)
    vp.write_text(json.dumps(val, ensure_ascii=False, indent=1) + NL, encoding="utf-8", newline=NL)
    bad = [t for t in tasks if not val[t]["ok"]]
    print("통과", len(tasks) - len(bad), "/", len(tasks), "실패:", " ".join(bad))
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
