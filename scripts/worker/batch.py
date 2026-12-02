"""티켓 여러 개를 차례로 워커(delegate)에 맡기고 결과를 한 폴더에 모은다.

지휘자는 시작 요청 1번 + 끝난 뒤 묶음 검토 1~2번만 쓰려는 용도다(docs/read-batch-measure-20261126.md).

    python scripts/worker/batch.py TICKETS.json            # 이 자리에서 돈다
    python scripts/worker/batch.py TICKETS.json --detach   # WMI 로 분리 실행(ssh 를 끊어도 산다, T-012) 후 바로 끝남
    python scripts/worker/batch.py TICKETS.json --plan     # 돌리지 않고 티켓끼리 겹치는 파일 · 함수만 본다(GPU 안 씀)
    python scripts/worker/batch.py --check-dir work/worker/batch/<id>   # 지난 배치의 diff 를 다시 차례로 적용해 본다

TICKETS.json = [{"id": "q1", "task": "...", "files": [...], "test_cmd": "...", "effort": "high"}, ...]
  repo 기본 이 저장소 루트, ref 기본 HEAD. 티켓에 repo · ref 를 따로 줄 수 있다.
결과: work/worker/batch/<배치 id>/
  <n>-<id>.json   delegate 결과(diff 뺀 것)        <n>-<id>.diff   전체 diff(로그 기준, 잘리지 않음)
  batch.log       진행 기록                         summary.md      티켓별 상태 · 시간 · 로컬 토큰 표
  plan.json       시작 전 겹침 점검                 apply.json      끝난 diff 를 차례로 적용해 본 결과
  all.diff        done 티켓 diff 를 모두 적용한 합본(충돌이 하나도 없을 때만)
  DONE            끝나면 생기는 표시(내용 = 요약 한 줄)
작업 트리는 diff 를 저장한 뒤 지운다. 반영(git apply)은 지휘자가 검토한 뒤 직접 한다.

12-02 묶음 점검(docs/batch-plan-20261202.md):
  시작 전 — 티켓의 files · 첫 줄(대상:)로 겹침을 본다. 같은 함수(또는 함수를 안 적은 같은 파일)는 'high',
            같은 파일의 다른 함수는 'file'. --strict 면 'high' 가 하나라도 있을 때 돌리지 않는다(종료 코드 2).
  끝난 뒤 — done 티켓의 diff 를 기준 커밋의 임시 작업 트리에 번호 순서대로 `git apply --check` → `git apply`.
            모두 들어가면 all.diff 를 쓰고, 막히면 어느 티켓에서 막혔는지 적는다. 결과는 바꾸지 않는다(점검만).
"""
import argparse
import json
import shutil
import subprocess
import sys
import time
from datetime import datetime
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import symbol_index as si  # noqa: E402  (표준 라이브러리만 쓴다 — --plan 은 워커 · 서버를 부르지 않는다)

OUT_BASE = ROOT / "work" / "worker" / "batch"


def _norm(p: str) -> str:
    p = p.replace("\\", "/").strip()
    return p[2:] if p.startswith("./") else p


# ── 시작 전: 겹침 점검 ───────────────────────────────────────────────────────
def ticket_scope(t: dict) -> dict:
    """티켓이 손댈 파일 · 함수. files 칸과 첫 줄(대상: …)을 합친다."""
    pt = si.parse_targets(t.get("task", ""))
    files = {_norm(f) for f in (t.get("files") or [])}
    syms: dict[str, set] = {}
    if pt:
        files |= {_norm(f) for f in pt["files"] + pt["new_files"]}
        for path, name in pt["symbols"]:
            syms.setdefault(_norm(path), set()).add(name)
    return {"files": files, "symbols": syms, "first_line": pt is not None,
            "repo": str(Path(t.get("repo", str(ROOT))).resolve()), "ref": t.get("ref") or "HEAD"}


def plan(tickets: list) -> dict:
    ids = [t.get("id") or f"t{n}" for n, t in enumerate(tickets, 1)]
    sc = [ticket_scope(t) for t in tickets]
    pairs = []
    for (i, a), (j, b) in combinations(enumerate(sc), 2):
        if a["repo"] != b["repo"]:
            continue
        shared = sorted(a["files"] & b["files"])
        if not shared:
            continue
        same_sym, level = {}, "file"
        for f in shared:
            sa, sb = a["symbols"].get(f), b["symbols"].get(f)
            if not sa or not sb:   # 한쪽이라도 함수를 안 적었으면 파일 전체가 범위다
                level = "high"
            elif sa & sb:
                same_sym[f] = sorted(sa & sb)
                level = "high"
        pairs.append({"a": ids[i], "b": ids[j], "files": shared, "same_symbols": same_sym, "level": level})
    return {"tickets": [{"id": ids[n], "files": sorted(s["files"]),
                         "symbols": {f: sorted(v) for f, v in s["symbols"].items()}, "first_line": s["first_line"]}
                        for n, s in enumerate(sc)],
            "overlaps": pairs,
            "high": sum(p["level"] == "high" for p in pairs),
            "no_scope": [ids[n] for n, s in enumerate(sc) if not s["files"]],
            "no_first_line": [ids[n] for n, s in enumerate(sc) if not s["first_line"]]}


def plan_lines(p: dict) -> list[str]:
    out = [f"겹침 {len(p['overlaps'])}쌍(high {p['high']}) · 범위 모름 {len(p['no_scope'])} · "
           f"첫 줄 없음 {len(p['no_first_line'])}"]
    for x in p["overlaps"]:
        what = "; ".join(f"{f}" + (f" · {', '.join(x['same_symbols'][f])}()" if f in x["same_symbols"] else "")
                         for f in x["files"])
        out.append(f"- [{x['level']}] {x['a']} ↔ {x['b']}: {what}")
    if p["no_scope"]:
        out.append(f"- 범위 모름(files · 첫 줄 둘 다 없음): {', '.join(p['no_scope'])}")
    return out


# ── 끝난 뒤: 차례 적용 점검 ──────────────────────────────────────────────────
def _git(cwd, *args, inp: bytes | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, input=inp)


def _err(r: subprocess.CompletedProcess) -> str:
    lines = (r.stderr or r.stdout or b"").decode("utf-8", "replace").strip().splitlines()
    return lines[0][:300] if lines else f"rc={r.returncode}"


def apply_check(repo: str | Path, base: str, diffs: list[tuple[str, Path]], out: Path) -> dict:
    """base 커밋의 임시 작업 트리에 diffs 를 차례로 적용해 본다. 모두 들어가면 out/all.diff 를 쓴다."""
    tmp = out / "_apply"
    if tmp.exists():
        _git(repo, "worktree", "remove", "--force", str(tmp))
        shutil.rmtree(tmp, ignore_errors=True)
    _git(repo, "worktree", "prune")
    r = _git(repo, "worktree", "add", "--detach", str(tmp), base)
    if r.returncode:
        return {"base": base, "error": "worktree add: " + _err(r), "results": [], "all_diff": None}
    results = []
    try:
        for stem, path in diffs:
            data = path.read_bytes() if path.exists() else b""
            if not data.strip():
                results.append({"ticket": stem, "status": "empty"})
                continue
            chk = _git(tmp, "apply", "--check", "-", inp=data)
            if chk.returncode:
                results.append({"ticket": stem, "status": "conflict", "error": _err(chk)})
                continue   # 막힌 티켓은 건너뛰고 다음 티켓을 계속 본다(뒤 티켓끼리의 충돌도 알 수 있게)
            ap = _git(tmp, "apply", "-", inp=data)
            results.append({"ticket": stem, "status": "ok" if ap.returncode == 0 else "conflict",
                            **({"error": _err(ap)} if ap.returncode else {})})
        clean = all(x["status"] in ("ok", "empty") for x in results) and any(x["status"] == "ok" for x in results)
        all_diff = None
        if clean:
            _git(tmp, "add", "-A", "-N")
            d = _git(tmp, "diff", "--binary")
            all_diff = out / "all.diff"
            all_diff.write_bytes(d.stdout)   # 바이트 그대로: CRLF 로 바뀌면 LF 원본에 안 들어간다(T-031)
    finally:
        _git(repo, "worktree", "remove", "--force", str(tmp))
        shutil.rmtree(tmp, ignore_errors=True)
        _git(repo, "worktree", "prune")
    return {"base": base, "results": results, "all_diff": str(all_diff) if all_diff else None}


def check_dir(out: Path, repo: str | Path = ROOT) -> dict:
    """지난 배치 폴더의 done 티켓 diff 를 기준 커밋별로 다시 적용해 본다(apply.json · all.diff 갱신)."""
    groups: dict[tuple, list] = {}
    for j in sorted(out.glob("[0-9][0-9]-*.json")):
        r = json.loads(j.read_text(encoding="utf-8"))
        if r.get("status") == "done" and r.get("base_commit"):
            groups.setdefault((r.get("repo") or str(repo), r["base_commit"]), []).append((j.stem, j.with_suffix(".diff")))
    res = [apply_check(rp, base, ds, out) for (rp, base), ds in groups.items()]
    if len(res) > 1:   # 기준 커밋이 여럿이면 합본을 만들지 않는다
        for x in res:
            if x.get("all_diff"):
                Path(x["all_diff"]).unlink(missing_ok=True)
                x["all_diff"] = None
                x["note"] = "기준 커밋이 여럿이라 합본을 만들지 않음"
    (out / "apply.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"groups": res}


def apply_lines(chk: dict) -> list[str]:
    out = []
    for g in chk["groups"]:
        if g.get("error"):
            out.append(f"- 기준 {g['base'][:10]}: 점검 못 함 — {g['error']}")
            continue
        ok = sum(x["status"] == "ok" for x in g["results"])
        out.append(f"- 기준 {g['base'][:10]}: done diff {len(g['results'])}개 중 차례 적용 {ok}개"
                   + (" · all.diff 씀" if g.get("all_diff") else "") + (f" · {g['note']}" if g.get("note") else ""))
        out += [f"  - 충돌 {x['ticket']}: {x.get('error', '')}" for x in g["results"] if x["status"] == "conflict"]
    return out or ["- done 티켓 없음"]


# ── 실행 ─────────────────────────────────────────────────────────────────────
def detach(tickets: Path, bid: str, strict: bool = False) -> int:
    """Win32_Process.Create 로 자신을 다시 띄운다. ssh 세션의 자식이 아니므로 세션이 끝나도 산다."""
    cmd = f'"{sys.executable}" -I "{Path(__file__).resolve()}" "{tickets.resolve()}" --id {bid}' + \
          (" --strict" if strict else "")
    ps = ("$r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments "
          f"@{{CommandLine = '{cmd}'; CurrentDirectory = '{ROOT}'}}; "
          "Write-Output (\"{0} {1}\" -f $r.ReturnValue, $r.ProcessId)")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    rc, _, pid = (r.stdout.strip() + "  ").partition(" ")
    print(json.dumps({"batch_id": bid, "out": str(OUT_BASE / bid), "wmi_rc": rc, "pid": pid.strip(),
                      "stderr": r.stderr.strip()[-300:]}, ensure_ascii=False))
    return 0 if rc == "0" else 1


def run(tickets: list, bid: str, strict: bool = False) -> int:
    out = OUT_BASE / bid
    out.mkdir(parents=True, exist_ok=True)
    log = (out / "batch.log").open("a", encoding="utf-8")

    def say(msg):
        log.write(f"{datetime.now():%H:%M:%S} {msg}\n")
        log.flush()

    pl = plan(tickets)
    (out / "plan.json").write_text(json.dumps(pl, ensure_ascii=False, indent=1), encoding="utf-8")
    for ln in plan_lines(pl):
        say(f"plan {ln}")
    if strict and pl["high"]:
        say("strict: high 겹침이 있어 돌리지 않음")
        (out / "DONE").write_text(f"refused high overlap {pl['high']}\n", encoding="utf-8")
        return 2

    import strata_worker as sw  # 분리 실행에서도 같은 워커 코드를 쓴다
    say(f"start {len(tickets)} tickets")
    rows, t0 = [], time.time()
    for n, t in enumerate(tickets, 1):
        tid = t.get("id") or f"t{n}"
        stem = f"{n:02d}-{tid}"
        say(f"[{stem}] delegate")
        ts = time.time()
        try:
            r = sw.delegate(t["task"], t.get("repo", str(ROOT)), t.get("ref"), t.get("files"), t.get("test_cmd"),
                            effort=t.get("effort"), keep_worktree=True)
        except Exception as ex:  # noqa: BLE001 - 한 티켓이 실패해도 다음 티켓으로
            r = {"status": "error", "error": repr(ex)[:800]}
        wall = round(time.time() - ts)
        diff = r.get("diff", "")
        wid = r.get("worker_id")
        if wid:
            lp = sw.LOGS / f"{wid}.json"
            if lp.exists():
                diff = json.loads(lp.read_text(encoding="utf-8")).get("diff", diff)
            r["worktree"] = sw.drop_tree(wid)
        r["repo"] = str(Path(t.get("repo", str(ROOT))).resolve())
        # newline="" : Windows 에서 \n 을 CRLF 로 바꾸면 LF 원본에 git apply 가 안 된다(T-031)
        with open(out / f"{stem}.diff", "w", encoding="utf-8", newline="") as fh:
            fh.write(diff or "")
        (out / f"{stem}.json").write_text(json.dumps({k: v for k, v in r.items() if k != "diff"}, ensure_ascii=False,
                                                     indent=1, default=str), encoding="utf-8")
        st = r.get("stats") or {}
        tests = r.get("tests") or {}
        rows.append({"n": n, "id": tid, "status": r["status"], "wall_s": wall, "attempts": r.get("attempts"),
                     "model_calls": st.get("model_calls"), "out_tok": st.get("out_tok"), "max_in": st.get("max_in"),
                     "tests": tests.get("passed"), "diff_stat": (r.get("diff_stat") or "").strip().splitlines()[-1:],
                     "worker_id": wid, "scope": len(r.get("scope_warnings") or [])})
        say(f"[{stem}] {r['status']} {wall}s")
    total = round(time.time() - t0)
    try:
        chk = check_dir(out)
    except Exception as ex:  # noqa: BLE001 - 점검이 실패해도 배치 결과는 남긴다
        chk = {"groups": [{"base": "?", "error": repr(ex)[:300], "results": []}]}
    for ln in apply_lines(chk):
        say(f"apply {ln.strip()}")
    ok = sum(x["status"] == "done" for x in rows)
    lines = [f"# 배치 {bid}", "", f"티켓 {len(rows)} · done {ok} · 전체 {total}초", "",
             "| # | id | 상태 | 초 | 시도 | 모델 호출 | 출력 토큰 | 최대 입력 | 테스트 | 범위 경고 | diff |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for x in rows:
        lines.append(f"| {x['n']} | {x['id']} | {x['status']} | {x['wall_s']} | {x['attempts']} | {x['model_calls']} | "
                     f"{x['out_tok']} | {x['max_in']} | {x['tests']} | {x['scope']} | {' '.join(x['diff_stat'])} |")
    lines += ["", "## 묶음 점검", "", "시작 전 겹침: " + plan_lines(pl)[0]] + plan_lines(pl)[1:]
    lines += ["", "끝난 뒤 차례 적용(번호 순서, done 만):"] + apply_lines(chk)
    flagged = [(x, json.loads((out / f"{x['n']:02d}-{x['id']}.json").read_text(encoding="utf-8")).get("scope_warnings"))
               for x in rows if x["scope"]]
    if flagged:   # 12-02: 지휘자가 묶음 검토에서 먼저 볼 곳 (범위 밖 파일 · 첫 줄에 없는 새 정의 · 중복 이름)
        lines += ["", "## 범위 경고", ""]
        lines += [f"- {x['n']:02d}-{x['id']}: {w}" for x, ws in flagged for w in ws]
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / "summary.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    say(f"done {ok}/{len(rows)} {total}s")
    (out / "DONE").write_text(f"done {ok}/{len(rows)} {total}s\n", encoding="utf-8")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("tickets", nargs="?")
    ap.add_argument("--detach", action="store_true", help="WMI 로 분리 실행하고 바로 끝난다")
    ap.add_argument("--id", help="배치 id (기본: 시각)")
    ap.add_argument("--plan", action="store_true", help="돌리지 않고 겹침 점검만 JSON 으로 출력")
    ap.add_argument("--strict", action="store_true", help="high 겹침이 있으면 돌리지 않는다(종료 코드 2)")
    ap.add_argument("--check-dir", help="지난 배치 폴더의 done diff 를 다시 차례로 적용해 본다")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if a.check_dir:
        chk = check_dir(Path(a.check_dir).resolve())
        print(json.dumps(chk, ensure_ascii=False, indent=1))
        return 0 if all(not g.get("error") and all(x["status"] != "conflict" for x in g["results"])
                        for g in chk["groups"]) else 1
    if not a.tickets:
        ap.error("tickets 가 필요하다(--check-dir 가 아니면)")
    bid = a.id or datetime.now().strftime("%Y%m%d-%H%M%S")
    tickets = json.loads(Path(a.tickets).read_text(encoding="utf-8"))
    pl = plan(tickets)
    if a.plan:
        print(json.dumps({**pl, "summary": plan_lines(pl)}, ensure_ascii=False, indent=1))
        return 2 if (a.strict and pl["high"]) else 0
    if a.strict and pl["high"]:   # 분리 실행 전에 바로 거절한다
        print("\n".join(["strict: high 겹침이 있어 돌리지 않음"] + plan_lines(pl)))
        return 2
    if a.detach:
        return detach(Path(a.tickets), bid, a.strict)
    return run(tickets, bid, a.strict)


if __name__ == "__main__":
    raise SystemExit(main())
