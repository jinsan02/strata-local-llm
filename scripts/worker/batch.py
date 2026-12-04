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
  all.diff        done 티켓 diff 를 모두 적용한 합본(누락 · 충돌이 하나도 없고 기준이 하나일 때만)
  DONE            끝나면 생기는 표시(내용 = 요약 한 줄)
작업 트리는 diff 를 저장한 뒤 지운다. 반영(git apply)은 지휘자가 검토한 뒤 직접 한다.

12-02 묶음 점검(docs/batch-plan-20261202.md):
  시작 전 — 티켓의 files · 첫 줄(대상:)로 겹침을 본다. 같은 함수(또는 함수를 안 적은 같은 파일)는 'high',
            같은 파일의 다른 함수는 'file'. --strict 면 'high' 가 하나라도 있을 때 돌리지 않는다(종료 코드 2).
  12-03 함수 ID — 이름을 기준 커밋 색인에서 '경로::클래스.함수' 로 바꿔 비교한다(A.work() 와 work() 가 같은 함수면 high).
            동명 후보 때문에 정할 수 없으면 'hold'(판정 보류, 겹침 없음이 아님). 첫 줄이 있으면 files 의 나머지는 읽기 전용이라 겹침이 아니다.
  끝난 뒤 — done 티켓의 diff 를 기준 커밋의 임시 작업 트리에 번호 순서대로 `git apply --check` → `git apply`.
            모두 들어가면 all.diff 를 쓰고, 막히면 어느 티켓에서 막혔는지 적는다. 결과는 바꾸지 않는다(점검만).
  12-03 무결성 — 점검을 시작하면 지난 all.diff 를 먼저 지운다. done 인데 diff 파일이 없거나 비면 실패,
            git 실패 · 기준(repo · base) 여럿도 실패. 전부 통과할 때만 임시 파일에 쓴 뒤 교체한다. --check-dir 는 실패면 1.
  12-04 인접 — 같은 기준 커밋에서 서로 다른 함수로 확인됐어도 두 함수 사이가 NEAR_GAP(=git diff 기본 문맥 3)줄 이하면
            'near'. 한쪽 diff 의 문맥 줄을 다른 쪽이 고치면 git apply 가 막히기 때문이다. 막지 않는다(--strict 는 high 만).
"""
import argparse
import json
import os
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
    return si.norm_path(p)


# ── 시작 전: 겹침 점검 ───────────────────────────────────────────────────────
# 12-03: 함수 ID 규칙을 워커와 같이 쓴다(si.parse_ticket · si.resolve_in_file). 첫 줄이 있으면 그것이 변경 범위이고
# files 의 나머지는 읽기만 하는 참고 파일이라 겹침으로 치지 않는다. 첫 줄이 없으면 files 전체를 변경 범위(파일 단위)로 본다.
LEVELS = ("high", "hold", "near", "file")
NEAR_GAP = 3        # git diff 기본 문맥 줄 수. 데이터로 고른 값이 아니다(docs/batch-plan-20261202.md 8절)


def ticket_scope(t: dict) -> dict:
    """티켓이 바꿀 파일 · 함수 이름. {'files', 'symbols': {파일: {이름}}, 'first_line', 'read_only', 'repo', 'ref', 'issues'}"""
    tk = si.parse_ticket(t.get("task", ""), t.get("files"))
    pt = tk["targets"]
    syms: dict[str, set] = {}
    if pt:
        files = set(pt["files"]) | set(pt["new_files"])
        for path, name in pt["symbols"]:
            syms.setdefault(path, set()).add(name)
    else:
        files = set(tk["read_files"])
    return {"files": files, "symbols": syms, "first_line": tk["first_line"] != "none", "read_only": tk["read_only"],
            "issues": tk["issues"], "repo": str(Path(t.get("repo", str(ROOT))).resolve()), "ref": t.get("ref") or "HEAD"}


class _Ids:
    """(repo, ref) 별 기준 커밋 색인. 로컬 git 저장소가 아니면 None(이름만 비교, '미검사')."""

    def __init__(self):
        self.idx, self.commit = {}, {}

    def head(self, repo: str, ref: str) -> str | None:
        k = (repo, ref)
        if k not in self.commit:
            r = _git(repo, "rev-parse", "--verify", f"{ref}^{{commit}}") if (Path(repo) / ".git").exists() else None
            self.commit[k] = r.stdout.decode().strip() if r is not None and r.returncode == 0 else None
        return self.commit[k]

    def index(self, repo: str, ref: str, paths: set) -> dict | None:
        c = self.head(repo, ref)
        if not c:
            return None
        k = (repo, c)
        have = self.idx.get(k)
        if have is None or not paths <= have[1]:
            want = sorted(paths | (have[1] if have else set()))
            self.idx[k] = (si.build(repo, c, [p for p in want if p.endswith(".py")]), set(want))
        return self.idx[k][0]

    def ids(self, s: dict, path: str, names: set) -> tuple[set, dict, bool]:
        """(확정 · 새 함수 ID, 보류 {이름: 후보 ID}, 색인 여부)."""
        idx = self.index(s["repo"], s["ref"], {path})
        if idx is None:
            return {f"{path}::{n}" for n in names}, {}, False
        sure, hold = set(), {}
        for n in names:
            r = si.resolve_in_file(idx, path, n)
            if r["status"] == "resolved":
                sure.add(r["id"])
            elif r["status"] == "ambiguous":
                hold[n] = set(r["candidates"])
            else:
                sure.add(f"{path}::{n}")       # 기준 커밋에 없음 — 새로 만들 함수
        return sure, hold, True


def _short(i: str) -> str:
    return i.split("::", 1)[-1]


def _pair_file(ids: _Ids, a: dict, b: dict, f: str) -> tuple[str, list[str], list[str]]:
    """한 파일에서 두 티켓의 겹침 수준과 (같은 함수, 보류 이유)."""
    sa, sb = a["symbols"].get(f), b["symbols"].get(f)
    if not sa or not sb:   # 한쪽이라도 함수를 안 적었으면 파일 전체가 범위다
        return "high", [], []
    ia, ha, ka = ids.ids(a, f, sa)
    ib, hb, kb = ids.ids(b, f, sb)
    same = sorted(_short(x) for x in ia & ib)
    if same:
        return "high", same, []
    why = []
    reach_a = ia.union(*ha.values()) if ha else set(ia)     # 각 티켓이 가리킬 수 있는 함수(확정 + 후보)
    reach_b = ib.union(*hb.values()) if hb else set(ib)
    for n, c in list(ha.items()) + list(hb.items()):
        other = reach_b if n in ha and c is ha.get(n) else reach_a
        msg = f"'{n}' 후보가 여럿({', '.join(sorted(_short(x) for x in c))})"
        if c & other and msg not in why:
            why.append(msg)
    if not (ka and kb):
        short = lambda s: {x.split(".")[-1] for x in s}  # noqa: E731
        if short(sa) & short(sb):
            why.append("색인 못 함(로컬 git 아님) — 같은 짧은 이름")
    elif ids.head(a["repo"], a["ref"]) != ids.head(b["repo"], b["ref"]):
        why.append("기준 커밋이 달라 같은 함수인지 확인 못 함")
    if why:
        return "hold", [], why
    near = _near(ids.index(a["repo"], a["ref"], {f}), reach_a, reach_b)
    return ("near", [], near) if near else ("file", [], [])


def _near(idx: dict | None, ia: set, ib: set) -> list[str]:
    """두 티켓이 가리킬 수 있는 기존 함수(확정 + 보류 후보) 사이가 NEAR_GAP 줄 이하인 짝. 새 함수는 위치를 몰라 뺀다."""
    if idx is None:
        return []
    span = {n["id"]: (n["start"], n["end"]) for n in idx["nodes"] if n.get("kind") != "module"}
    out = []
    for x in sorted(ia):
        for y in sorted(ib):
            if x in span and y in span:
                (s1, e1), (s2, e2) = span[x], span[y]
                gap = max(s2 - e1, s1 - e2) - 1          # 두 범위 사이의 줄 수(겹치거나 안에 들면 음수)
                if gap <= NEAR_GAP:
                    out.append(f"{_short(x)} ↔ {_short(y)} 사이 {max(gap, 0)}줄")
    return out


def plan(tickets: list) -> dict:
    ids_ = [t.get("id") or f"t{n}" for n, t in enumerate(tickets, 1)]
    sc = [ticket_scope(t) for t in tickets]
    ids = _Ids()
    pairs = []
    for (i, a), (j, b) in combinations(enumerate(sc), 2):
        if a["repo"] != b["repo"]:
            continue
        shared = sorted(a["files"] & b["files"])
        if not shared:
            continue
        same_sym, held, near, level = {}, {}, {}, "file"
        for f in shared:
            lv, same, why = _pair_file(ids, a, b, f)
            if same:
                same_sym[f] = same
            if why:
                (near if lv == "near" else held)[f] = why
            if LEVELS.index(lv) < LEVELS.index(level):
                level = lv
        pairs.append({"a": ids_[i], "b": ids_[j], "files": shared, "same_symbols": same_sym, "held": held,
                      **({"near": near} if near else {}), "level": level})
    return {"tickets": [{"id": ids_[n], "files": sorted(s["files"]),
                         "symbols": {f: sorted(v) for f, v in s["symbols"].items()}, "first_line": s["first_line"],
                         "read_only": s["read_only"], **({"issues": s["issues"]} if s["issues"] else {})}
                        for n, s in enumerate(sc)],
            "overlaps": pairs,
            "high": sum(p["level"] == "high" for p in pairs),
            "hold": sum(p["level"] == "hold" for p in pairs),
            "near": sum(p["level"] == "near" for p in pairs),
            "no_scope": [ids_[n] for n, s in enumerate(sc) if not s["files"]],
            "no_first_line": [ids_[n] for n, s in enumerate(sc) if not s["first_line"]]}


def plan_lines(p: dict) -> list[str]:
    out = [f"겹침 {len(p['overlaps'])}쌍(high {p['high']} · 판정 보류 {p.get('hold', 0)} · 인접 {p.get('near', 0)}) · 범위 모름 {len(p['no_scope'])} · "
           f"첫 줄 없음 {len(p['no_first_line'])}"]
    for x in p["overlaps"]:
        what = "; ".join(f"{f}" + (f" · {', '.join(x['same_symbols'][f])}()" if f in x["same_symbols"] else "")
                         + (f" ({' / '.join(x['held'][f])})" if f in x.get("held", {}) else "")
                         + (f" (인접: {' / '.join(x['near'][f])})" if f in x.get("near", {}) else "")
                         for f in x["files"])
        out.append(f"- [{x['level']}] {x['a']} ↔ {x['b']}: {what}")
    if p["no_scope"]:
        out.append(f"- 범위 모름(files · 첫 줄 둘 다 없음): {', '.join(p['no_scope'])}")
    bad = [f"{t['id']}: {'; '.join(t['issues'])}" for t in p["tickets"] if t.get("issues")]
    if bad:
        out.append(f"- 첫 줄을 다 읽지 못함: {' | '.join(bad)}")
    return out


# ── 끝난 뒤: 차례 적용 점검 ──────────────────────────────────────────────────
def _git(cwd, *args, inp: bytes | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, input=inp)


def _err(r: subprocess.CompletedProcess) -> str:
    lines = (r.stderr or r.stdout or b"").decode("utf-8", "replace").strip().splitlines()
    return lines[0][:300] if lines else f"rc={r.returncode}"


# 12-03 P0: done 인데 diff 가 없거나 비면 실패다. 점검을 시작하면 지난 합본부터 지우고(무효화),
# 모든 done 티켓이 한 기준(repo · base)에서 차례로 들어갈 때만 새 합본을 임시 파일 → 교체로 낸다.
FAIL = ("missing", "empty", "conflict", "git_error", "no_base")


def apply_check(repo: str | Path, base: str, diffs: list[tuple[str, Path]], work: Path) -> tuple[dict, bytes | None]:
    """base 커밋의 임시 작업 트리에 diffs 를 차례로 적용해 본다. (결과, 모두 들어갔을 때의 합본 바이트)."""
    tmp = work / "_apply"
    if tmp.exists():
        _git(repo, "worktree", "remove", "--force", str(tmp))
        shutil.rmtree(tmp, ignore_errors=True)
    _git(repo, "worktree", "prune")
    g = {"repo": str(repo), "base": base, "results": []}
    r = _git(repo, "worktree", "add", "--detach", str(tmp), base)
    if r.returncode:
        g["error"] = "worktree add: " + _err(r)
        return g, None
    combined = None
    try:
        for stem, path in diffs:
            if not path.exists():
                g["results"].append({"ticket": stem, "status": "missing", "error": f"diff 파일 없음: {path.name}"})
                continue
            data = path.read_bytes()
            if not data.strip():
                g["results"].append({"ticket": stem, "status": "empty", "error": "done 인데 diff 가 비어 있음"})
                continue
            chk = _git(tmp, "apply", "--check", "-", inp=data)
            if chk.returncode:
                g["results"].append({"ticket": stem, "status": "conflict", "error": _err(chk)})
                continue   # 막힌 티켓은 건너뛰고 다음 티켓을 계속 본다(뒤 티켓끼리의 충돌도 알 수 있게)
            ap = _git(tmp, "apply", "-", inp=data)
            g["results"].append({"ticket": stem, "status": "ok" if ap.returncode == 0 else "git_error",
                                 **({"error": "apply: " + _err(ap)} if ap.returncode else {})})
        if g["results"] and all(x["status"] == "ok" for x in g["results"]):
            a = _git(tmp, "add", "-A", "-N")
            d = _git(tmp, "diff", "--binary") if a.returncode == 0 else a
            if a.returncode or d.returncode:
                g["error"] = ("add -N: " if a.returncode else "diff: ") + _err(d)
            elif not d.stdout.strip():
                g["error"] = "합본 diff 가 비어 있음"
            else:
                combined = d.stdout
    finally:
        _git(repo, "worktree", "remove", "--force", str(tmp))
        shutil.rmtree(tmp, ignore_errors=True)
        _git(repo, "worktree", "prune")
    return g, combined


def check_dir(out: Path, repo: str | Path = ROOT) -> dict:
    """배치 폴더의 done 티켓 diff 를 기준(repo · base)별로 차례 적용해 본다. apply.json 을 쓰고,
    모두 통과하고 기준이 하나일 때만 all.diff 를 낸다. 반환 'ok' 가 False 면 합본은 없다."""
    final = out / "all.diff"
    invalidated = final.exists()
    if invalidated:                 # 지난 합본은 이번 점검이 통과하기 전까지 유효하지 않다
        final.unlink()
    res = {"ok": False, "reasons": [], "groups": [], "tickets": 0, "all_diff": None, "invalidated_previous": invalidated}
    groups: dict[tuple, list] = {}
    try:
        for j in sorted(out.glob("[0-9][0-9]-*.json")):
            r = json.loads(j.read_text(encoding="utf-8"))
            if r.get("status") != "done":
                continue
            res["tickets"] += 1
            if not r.get("base_commit"):
                res["groups"].append({"repo": r.get("repo") or str(repo), "base": None,
                                      "results": [{"ticket": j.stem, "status": "no_base", "error": "base_commit 없음"}]})
                continue
            key = (str(Path(r.get("repo") or str(repo)).resolve()), r["base_commit"])
            groups.setdefault(key, []).append((j.stem, j.with_suffix(".diff")))
        combined = {}
        for (rp, base), ds in groups.items():
            g, c = apply_check(rp, base, ds, out)
            res["groups"].append(g)
            if c is not None:
                combined[(rp, base)] = c
    except Exception as ex:  # noqa: BLE001 - 점검이 깨져도 합본은 내지 않고 이유를 남긴다
        res["reasons"].append(f"점검 오류: {ex!r}"[:300])
    bad = [f"{x['ticket']}: {x['status']} — {x.get('error', '')}" for g in res["groups"] for x in g["results"]
           if x["status"] in FAIL]
    res["reasons"] += bad + [f"기준 {str(g['base'])[:10]}: {g['error']}" for g in res["groups"] if g.get("error")]
    keys = {(g["repo"], g["base"]) for g in res["groups"]}
    if len(keys) > 1:
        res["reasons"].append(f"기준(repo · base)이 {len(keys)}개라 합본을 만들 수 없음")
    if res["tickets"] == 0:
        res["note"] = "done 티켓 없음 — 합본 없음"
    res["ok"] = not res["reasons"]
    if res["ok"] and res["tickets"] and len(combined) == 1:
        part = out / f"all.diff.part-{os.getpid()}"
        part.write_bytes(next(iter(combined.values())))   # 바이트 그대로(T-031)
        os.replace(part, final)
        res["all_diff"] = str(final)
    (out / "apply.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


def apply_lines(chk: dict) -> list[str]:
    out = []
    if chk.get("invalidated_previous"):
        out.append("- 지난 all.diff 를 지우고 다시 점검함")
    for g in chk.get("groups", []):
        n_ok = sum(x["status"] == "ok" for x in g["results"])
        out.append(f"- 기준 {str(g['base'])[:10]}: done diff {len(g['results'])}개 중 차례 적용 {n_ok}개")
        out += [f"  - {x['status']} {x['ticket']}: {x.get('error', '')}" for x in g["results"] if x["status"] in FAIL]
        if g.get("error"):
            out.append(f"  - 점검 실패: {g['error']}")
    if chk.get("note"):
        out.append(f"- {chk['note']}")
    out.append("- all.diff 씀" if chk.get("all_diff") else
               "- all.diff 없음" + ("" if chk.get("ok") else f" (실패 {len(chk.get('reasons', []))}건)"))
    return out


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
        (out / "all.diff").unlink(missing_ok=True)
        chk = {"ok": False, "groups": [], "reasons": [f"점검 오류: {ex!r}"[:300]]}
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
        d = Path(a.check_dir).resolve()
        if not d.is_dir():
            print(json.dumps({"ok": False, "reasons": [f"배치 폴더 없음: {d}"]}, ensure_ascii=False))
            return 1
        chk = check_dir(d)
        print(json.dumps(chk, ensure_ascii=False, indent=1))
        return 0 if chk["ok"] else 1   # 12-03: 누락 · 빈 diff · 충돌 · git 실패 · 기준 여럿이면 1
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
