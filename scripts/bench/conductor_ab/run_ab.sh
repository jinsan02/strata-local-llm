#!/usr/bin/env bash
# 지휘자 code_index A/B (docs/conductor-index-ab-20261203.md). 사용: run_ab.sh <model> <task...>  (환경 REPS="1 2 3" · DRY=1)
# 12-04 사용자 결정으로 설계 변경: D0 = 지휘자 혼자(워커 · MCP 없음), D1 = 구현은 워커에 위임(code_index 허용). 과제 안에서 ABBA(D0 D1 D1 D0 D0 D1). 한 번에 한 세션.
set -u
A="$(cd "$(dirname "$0")" && pwd)"
MODEL="$1"; shift
COMMIT=6a69a83d8d89c6a01d554a8ad1b420cbb45fb4bc
REPS="${REPS:-1 2 3}"
LOCAL_ALLOW="Read,Edit,Write,Glob,Grep,Bash(git diff:*),Bash(git status:*),Bash(git apply:*)"; MCP_ALLOW="mcp__strata-worker__delegate_code_task,mcp__strata-worker__worker_status,mcp__strata-worker__code_index"
log() { echo "[ab] $(date +%Y-%m-%dT%H:%M:%S) $*" | tee -a "$A/out/ab.log"; }
run_one() {
  local task=$1 rep=$2 arm=$3
  local run="ab_${arm}_${task}_r${rep}" L="$A/runs/ab_${arm}_${task}_r${rep}"
  local M='C:\strata-ab\m\'"$run"
  ssh -o BatchMode=yes desktop-5070 "C:\strata-ab\prep.cmd $run" | tr -d '\r' | tee -a "$A/out/ab.log" | grep -q "prep ok" || { log "$run prep 실패"; return 1; }
  rm -rf "$L"; git clone -q --no-checkout "$A/packaging.bundle" "$L" && git -C "$L" config core.autocrlf false && git -C "$L" checkout -q -B ab $COMMIT || { log "$run 로컬 clone 실패"; return 1; }
  local note; note="$(cat "$A/note_$(echo $arm | tr A-Z a-z).md")"
  { cat "$A/prompts/$task.md"; printf '%s\n' "${note//__M__/$M}"; } > "$A/out/$run.prompt.md"
  local dis="WebFetch,WebSearch,Task" allow="$LOCAL_ALLOW" mcp="$A/mcp_none.json"; [ "$arm" = D1 ] && { allow="$LOCAL_ALLOW,$MCP_ALLOW"; mcp="$A/mcp.json"; }
  log "$run 시작 (model $MODEL)"
  if [ "${DRY:-0}" = 1 ]; then log "$run DRY"; return 0; fi
  local t0=$(date +%s)
  ( cd "$L" && timeout 3600 claude -p --model "$MODEL" --output-format stream-json --verbose --max-turns 40 \
      --setting-sources project --no-session-persistence --permission-mode acceptEdits \
      --strict-mcp-config --mcp-config "$mcp" --allowedTools "$allow" --disallowedTools "$dis" \
      < "$A/out/$run.prompt.md" > "$A/out/$run.jsonl" 2> "$A/out/$run.err" )
  local rc=$? t1=$(date +%s)
  git -C "$L" add -A && { git -C "$L" reset -q -- _worker 2>/dev/null; git -C "$L" diff --cached HEAD > "$A/out/$run.diff"; }
  log "$run 끝 rc=$rc $((t1-t0))s diff $(wc -c < "$A/out/$run.diff")B"
  scp -q "$A/out/$run.jsonl" "$A/out/$run.diff" "desktop-5070:C:/strata-ab/out/" && \
    ssh -o BatchMode=yes desktop-5070 "C:\ProgramData\anaconda3\envs\strata_local_llm\python.exe C:\strata-ab\post.py $run $task $arm $rep" | tr -d '\r' | tee -a "$A/out/ab.log"
}
for task in "$@"; do
  for rep in $REPS; do
    if [ $((rep % 2)) = 1 ]; then arms="D0 D1"; else arms="D1 D0"; fi
    [ -n "${ARMS:-}" ] && arms="$ARMS"
    for arm in $arms; do run_one "$task" "$rep" "$arm"; done
  done
done
log "done"
