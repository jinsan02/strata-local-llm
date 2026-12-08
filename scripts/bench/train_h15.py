"""H15 플레이북 학습 — docs/h15-plan-20261208.md 4절. 가중치는 그대로, 굴림 결과에서 '작업 지침'을 만든다.
학습 세트(configs/eval/h15-train, split.json 의 feedback 16개)만 쓴다. 평가 세트(X3 · Y · T)는 보지 않는다.
굴림은 운영 설정 그대로의 run_x3(64K · high · H9 · H10 · H11 · H13a · card-coding · E2)이고, 원장에는 phase=train 으로 남는다.
반성 · 정리는 같은 로컬 모델(서버 /v1/chat/completions)이 한다. 서버는 이 스크립트 밖에서 띄워 둔다.

    python scripts/bench/train_h15.py ace [--epochs 2] [--out work/stage/h15/ace] [--resume]

단계마다 state.json · log.jsonl 을 저장하므로 끊겨도 --resume 으로 이어 간다.
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import random
import re
import subprocess
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_x3 as X  # noqa: E402

ROOT = HERE.parents[1]
PY = sys.executable
SET = X.TASK_SETS["h15"]
OPS = ["--mode", "navigate", "--task-set", "h15", "--harness", "H13a", "--tool-out", "chars", "--reasoning-echo", "none",
       "--final-turn", "none", "--seed-per-rep", "--sampling", "card-coding", "--edit-apply", "lenient", "--edit-strip", "on",
       "--ctx", "65536", "--effort", "high", "--engine-id", "E2", "--run-tests", "tests-only", "--h10", "on", "--h11", "on",
       "--model-id", "M0", "--model-sha256", X.M0_SHA]
ITEM_MAX = 220          # 항목 하나 글자 상한
RENDER_MAX = X.PLAYBOOK_MAX_CHARS - 300
DUP_RATIO = 0.75
REFLECT_TOKENS = 6144


# ── 공통: 굴림 · 기록 요약 · 모델 호출 ──────────────────────────────────────
def split():
    return json.loads((SET / "split.json").read_text(encoding="utf-8"))


def task_text(task):
    return (SET / task / "prompt.md").read_text(encoding="utf-8")


def train_names() -> set[str]:
    """학습 과제의 함수 이름(지침이 특정 과제를 외우지 않게 거른다)."""
    out = set()
    for p in SET.glob("*/task.json"):
        src = json.loads(p.read_text(encoding="utf-8")).get("source", {})
        if src.get("func"):
            out |= {src["func"], src["func"].split(".")[-1]}
        out.add(p.parent.name)
    return {n for n in out if len(n) >= 5}


def rollout(task: str, rep: int, prefix: str, playbook: Path | None) -> dict:
    cmd = [PY, "-u", str(HERE / "run_x3.py"), *OPS, "--tasks", task, "--prefix", prefix, "--rep-start", str(rep), "--repeat", "1"]
    if playbook is not None:
        cmd += ["--playbook", str(playbook)]
    t0 = time.time()
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONUTF8": "1"})
    last = next((ln for ln in reversed(r.stdout.splitlines()) if ln.startswith("{") and '"error_type"' in ln), None)
    run_dir = ROOT / "experiments" / "runs" / f"{prefix}_m0_e2_s0_ctx64k_nav_{task}"
    res = {"task": task, "rep": rep, "rc": r.returncode, "wall_s": round(time.time() - t0)}
    if last is None:
        return {**res, "error_type": "crash", "pass": False, "stderr": r.stderr[-800:]}
    js = json.loads(last)
    tools = json.loads((run_dir / f"tools_r{rep}.json").read_text(encoding="utf-8")) if (run_dir / f"tools_r{rep}.json").exists() else []
    grade = json.loads((run_dir / f"grade_r{rep}.json").read_text(encoding="utf-8")) if (run_dir / f"grade_r{rep}.json").exists() else {}
    return {**res, "error_type": js["error_type"], "pass": js["error_type"] == "pass", "hidden": js.get("hidden"),
            "tool_calls": js.get("tool_calls"), "run": js.get("run"), "tools": tools, "grade": grade}


def trace_text(r: dict, limit: int = 7000) -> str:
    """도구 호출 기록을 짧게: 순서 · 도구 · 인자 요약 · 결과 앞부분."""
    rows = []
    for k, t in enumerate(r.get("tools", []), 1):
        name = t.get("name") or t.get("tool") or "?"
        args = t.get("args") or t.get("arguments") or {}
        if isinstance(args, dict):
            a = ", ".join(f"{key}={str(v)[:80]!r}" for key, v in args.items() if key not in ("new_string", "old_string", "content"))
            if "old_string" in args:
                a += f", old_string={len(str(args['old_string']))}자"
        else:
            a = str(args)[:160]
        out = f"{'성공' if str(t.get('ok')) == 'True' else '실패'}, 결과 {t.get('out_chars', '?')}자" + (
            f" (잘림 {t['truncated']}자)" if str(t.get("truncated", "0")) not in ("0", "") else "")
        if t.get("error"):
            out += f", 오류: {str(t['error'])[:160]}"
        rows.append(f"{k}. {name}({a}) -> {out}")
    s = "\n".join(rows)
    if len(s) > limit:
        s = s[: limit // 2] + "\n...(중략)...\n" + s[-limit // 2:]
    g = r.get("grade", {})
    verdict = f"결과: {'통과' if r['pass'] else '실패'} (error_type {r['error_type']}, 숨은 테스트 {r.get('hidden')})"
    detail = (g.get("full") or g.get("public") or r.get("stderr") or "")[-2500:]
    return f"{s}\n\n{verdict}\n채점 로그(끝부분):\n{detail}"


def llm(system: str, user: str, max_tokens: int = REFLECT_TOKENS) -> str:
    key = os.environ.get("STRATA_API_KEY", "strata-local")
    for attempt in range(2):
        try:
            data, _ = X.chat_once("http://127.0.0.1:8080", key, [{"role": "system", "content": system}, {"role": "user", "content": user}],
                                  max_tokens, 1800)
            return data["choices"][0]["message"].get("content") or ""
        except Exception as e:  # noqa: BLE001
            if attempt:
                return f"(호출 실패 {type(e).__name__})"
            time.sleep(10)
    return ""


def parse_json(text: str):
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    m = re.search(r"```(?:json)?\s*(\{.*?\}|\[.*?\])\s*```", text, re.S) or re.search(r"(\{.*\}|\[.*\])", text, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError:
        return None


# ── 플레이북 상태 ───────────────────────────────────────────────────────────
class Book:
    def __init__(self, path: Path):
        self.path = path
        self.items = json.loads(path.read_text(encoding="utf-8"))["items"] if path.exists() else []
        self.eval_terms = X.eval_leak_terms()
        self.train_terms = train_names()

    def save(self):
        self.path.write_text(json.dumps({"items": self.items}, ensure_ascii=False, indent=1), encoding="utf-8")

    def next_id(self):
        return f"P{max([int(i['id'][1:]) for i in self.items] + [0]) + 1:03d}"

    def with_ids(self):
        return "\n".join(f"[{i['id']}] {i['text']}" for i in self.items) or "(아직 항목 없음)"

    def check(self, text: str) -> str | None:
        """넣을 수 없는 이유(없으면 None)."""
        if not text or len(text) > ITEM_MAX:
            return "길이"
        if X.playbook_leaks(text, self.eval_terms):
            return "평가 세트 이름"
        if any(re.search(r"(?<![\w.])" + re.escape(n) + r"(?!\w)", text) for n in self.train_terms):
            return "학습 과제 이름"
        for it in self.items:
            if difflib.SequenceMatcher(None, it["text"], text).ratio() >= DUP_RATIO:
                return f"중복 {it['id']}"
        return None

    def add(self, text: str, origin: str) -> str | None:
        why = self.check(text)
        if why:
            return why
        self.items.append({"id": self.next_id(), "text": text, "helpful": 0, "harmful": 0, "origin": origin})
        return None

    def tag(self, iid: str, tag: str):
        for it in self.items:
            if it["id"] == iid and tag in ("helpful", "harmful"):
                it[tag] += 1

    def render(self) -> str:
        """에이전트에게 줄 글. 길면 점수(도움 - 해로움)가 낮고 오래된 항목부터 뺀다."""
        keep = sorted(self.items, key=lambda i: (-(i["helpful"] - i["harmful"]), i["id"]))
        out = []
        for it in keep:
            if it["harmful"] - it["helpful"] >= 2:
                continue
            line = f"- {it['text']}"
            if sum(len(x) + 1 for x in out) + len(line) > RENDER_MAX:
                break
            out.append(line)
        order = {f"- {i['text']}": i["id"] for i in self.items}
        return "\n".join(sorted(out, key=lambda ln: order[ln]))


# ── ACE: 생성 → 반성 → 정리(차이 항목만 기계적으로 병합) ─────────────────────
REFLECT_SYS = ("너는 코딩 에이전트의 작업 기록을 검토하는 반성 담당이다. 에이전트는 파이썬 저장소에서 list_files · grep · read_file · "
               "edit_file (테스트 작성 과제는 run_tests 도) 도구로 과제를 수행했고, 숨은 테스트로 채점되었다. 기록과 결과를 보고 "
               "무엇이 결과를 갈랐는지 구체적으로 짚어라. 답은 JSON 하나로만.")
REFLECT_USER = """### 과제
{task}

### 에이전트가 받은 작업 지침 (번호 붙음)
{book}

### 작업 기록과 채점 결과
{trace}

다음 JSON 으로 답하라:
{{"diagnosis": "결과를 가른 원인 (2~4문장)",
  "key_insight": "다음에 비슷한 과제에서 쓸 수 있는 교훈 한 가지 (구체적 행동으로)",
  "item_tags": [{{"id": "P001", "tag": "helpful|harmful|neutral"}}]}}
item_tags 에는 이번 작업에 실제로 영향을 준 지침 항목만 넣는다."""
CURATE_SYS = ("너는 코딩 에이전트용 작업 지침서를 관리하는 정리 담당이다. 새 교훈을 지침서에 더할지 정한다. "
              "지침은 다른 저장소 · 다른 과제에도 통하는 일반 행동 규칙이어야 한다. 특정 파일 · 함수 · 테스트 이름은 쓰지 않는다. 답은 JSON 하나로만.")
CURATE_USER = """### 지금 지침서
{book}

### 이번 반성
{reflection}

지침서에 없는 새 규칙만 0~2개 더하라. 이미 있는 항목과 뜻이 같으면 더하지 마라. 각 규칙은 한 문장, {item_max}자 이내, 행동으로 쓴다.
{{"add": ["..."]}}"""


def ace(a):
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    book = Book(out / "state.json")
    logp = out / "log.jsonl"
    done = {(j["epoch"], j["task"]) for j in map(json.loads, logp.read_text(encoding="utf-8").splitlines())} if (a.resume and logp.exists()) else set()
    if not a.resume and logp.exists():
        raise SystemExit(f"{logp} 가 이미 있다. 이어 가려면 --resume")
    tasks = split()["feedback"]
    for ep in range(1, a.epochs + 1):
        order = tasks[:]
        random.Random(1208 + ep).shuffle(order)
        for task in order:
            if (ep, task) in done:
                continue
            pb_file = out / "playbook.md"
            txt = book.render()
            pb_file.write_text(txt + "\n", encoding="utf-8")
            r = rollout(task, ep, a.prefix, pb_file if txt.strip() else None)
            refl_raw = llm(REFLECT_SYS, REFLECT_USER.format(task=task_text(task), book=book.with_ids(), trace=trace_text(r)))
            refl = parse_json(refl_raw) or {}
            for t in refl.get("item_tags", []) if isinstance(refl.get("item_tags"), list) else []:
                if isinstance(t, dict):
                    book.tag(str(t.get("id")), str(t.get("tag")))
            cur_raw = llm(CURATE_SYS, CURATE_USER.format(book=book.with_ids(), reflection=json.dumps(
                {k: refl.get(k) for k in ("diagnosis", "key_insight")}, ensure_ascii=False), item_max=ITEM_MAX), 3072)
            cur = parse_json(cur_raw) or {}
            added, rejected = [], []
            for s in (cur.get("add") or [])[:2] if isinstance(cur, dict) else []:
                why = book.add(str(s).strip(), task)
                (rejected if why else added).append(s if not why else f"{why}: {s}")
            book.save()
            rec = {"epoch": ep, "task": task, "pass": r["pass"], "error_type": r["error_type"], "hidden": r.get("hidden"),
                   "wall_s": r["wall_s"], "playbook_chars": len(txt), "items": len(book.items), "added": added, "rejected": rejected,
                   "diagnosis": refl.get("diagnosis"), "reflect_ok": bool(refl), "curate_ok": bool(cur)}
            with logp.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            print(json.dumps({k: rec[k] for k in ("epoch", "task", "pass", "error_type", "items", "wall_s")}, ensure_ascii=False), flush=True)
    final = book.render()
    (out / "playbook.md").write_text(final + "\n", encoding="utf-8")
    X.load_playbook(out / "playbook.md")   # 길이 · 누출 최종 확인 (어기면 멈춤)
    print("[h15] ace done items", len(book.items), "chars", len(final), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("method", choices=["ace"])
    ap.add_argument("--epochs", type=int, default=2)
    ap.add_argument("--out", default=str(ROOT / "work" / "stage" / "h15" / "ace"))
    ap.add_argument("--prefix", default="h15ace")
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()
    X.apply_sampling("card-coding")
    {"ace": ace}[a.method](a)


if __name__ == "__main__":
    main()
