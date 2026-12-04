# 지휘자 code_index A/B 측정 준비 (12-03) → 12-04 직접 vs 위임으로 바꿔 실행 (6절)

이 문서는 측정의 틀(고정 조건 · 재현 명령 · 기록 양식)만 정한다. 모델 · API 비용이 드는 실행은 하지 않았고, 코드 변경(P0 · P1)과 섞어 돌리지 않는다.

## 1. 지금 있는 수치가 말하는 것과 말하지 않는 것

| 수치 | 무엇의 측정인가 | 쓰면 안 되는 곳 |
| --- | --- | --- |
| x3h12 → x3h12p: 통과 23/30 → 23/30, 누적 입력 9.03M → 8.26M(−8.5%), 모델 시간 214.4 → 234.6분(+9.4%) | **워커**(로컬 모델 STRATA)의 대상 함수 본문 미리 넣기. 입력 토큰은 로컬 모델 토큰이다 | 지휘자(클라우드 모델)의 토큰 · 비용 절감 근거. 지휘자 쪽은 아직 잰 적이 없다 |
| `docs/ontology-index-20261202.md` 4절 outline 길이 비율(3.4~18.7%) | 파일 전체 대비 개요 글자 수 | 실제 세션 토큰 절감. 지휘자가 개요를 본 뒤 파일을 다시 읽으면 줄지 않는다 |

## 2. 비교 설계

| 항목 | 정함 |
| --- | --- |
| 바꾸는 것 하나 | 지휘자가 MCP `code_index` 를 쓸 수 있는가. C0 = `--disallowedTools mcp__strata-worker__code_index`, C1 = 허용 |
| 고정 | 저장소 커밋 SHA · 과제(티켓 문장 · 프롬프트 파일) · 지휘자 모델 id · Claude Code 버전(지금 2.1.328) · 워크플로(같은 프롬프트, 새 세션, `--resume` 없음) · 워커 설정(`configs/worker.json` SHA256, `preload_targets: on` 그대로) · 워커 노력치 · STRATA 서버 문맥 · MCP 설정 파일 SHA256 |
| 과제 | 지휘자가 함수 · 관련 테스트를 찾아야 하는 과제 6개를 따로 고정한다(정답 · 숨은 테스트는 지휘자에게 주지 않음, F1 · `final_eval/` 은 쓰지 않음). 이 문서는 과제를 정하지 않는다 |
| 반복 · 순서 | 과제마다 C0 · C1 각 3회 = 36회. 과제 안에서 ABBA 순서(C0 C1 C1 C0 C0 C1)로 시간대 영향을 나눈다. 한 번에 한 세션만 |
| 통과 판정 | 세션이 끝난 작업 트리의 diff 를 같은 커밋의 새 작업 트리에 적용 → 숨은 테스트. 지휘자가 반영하지 않고 끝나면 실패 |
| 배치 효과 | 따로 잰다: B0 = 티켓을 하나씩 `delegate_code_task`, B1 = `scripts/worker/batch.py` 한 번. code_index 조건(C1)과 워커 설정은 고정. A/B 와 같은 회차에 섞지 않는다 |
| GPU | 워커가 돌므로 본체 GPU 가 필요하다. critconn 세션과 시간을 맞추고 사용자 확정 뒤에만 |

## 3. 지표

| 지표 | 얻는 곳 |
| --- | --- |
| 과제 통과율 | 숨은 테스트(2절) |
| 클라우드 입력 토큰 — 캐시 아닌 입력 · 캐시 쓰기 · 캐시 읽기 | stream-json 의 요청별 `usage` 합과 `result` 줄 `usage` 를 둘 다 적는다(`conductor_usage.py`) |
| 클라우드 출력 토큰 | 같은 곳 `output_tokens` |
| 모델 요청 수 | assistant 메시지 id 개수 |
| 지휘자 재작업 | 첫 위임 뒤 지휘자가 직접 고친 횟수(Edit · Write 류), 위임 호출 수(재위임 포함) |
| 전체 시간 | `result.duration_ms`(워커 대기 포함) |
| 참고 | `code_index` 호출 수, `total_cost_usd`(표시값, 요금 근거로는 토큰을 쓴다) |

## 4. 재현 명령 (노트북 PowerShell, 아직 실행하지 않음)

실행 전 한 번 확인할 것: stream-json 줄 형식이 `conductor_usage.py` 의 가정(assistant `message.id` · `usage` · `tool_use`, 마지막 `result`)과 맞는지, `-p` 모드에서 MCP 도구 권한이 묻지 않고 허용되는지.

```powershell
$commit = "<고정 커밋>"; $model = "<지휘자 모델 id>"; $mcp = "<strata-worker MCP 설정 파일>"
$allow = "mcp__strata-worker__delegate_code_task mcp__strata-worker__worker_status mcp__strata-worker__code_index Read Grep Glob Edit Write Bash"
```

```powershell
claude -p (Get-Content "ab\tasks\t1.md" -Raw) --model $model --output-format stream-json --verbose --strict-mcp-config --mcp-config $mcp --allowedTools $allow --disallowedTools "mcp__strata-worker__code_index" > "ab\runs\C0-t1-r1.jsonl"
```

```powershell
claude -p (Get-Content "ab\tasks\t1.md" -Raw) --model $model --output-format stream-json --verbose --strict-mcp-config --mcp-config $mcp --allowedTools $allow > "ab\runs\C1-t1-r1.jsonl"
```

```powershell
python scripts\bench\conductor_usage.py "ab\runs\C1-t1-r1.jsonl" --arm C1 --task t1 --rep 1 --tsv "ab\conductor-ab.tsv"
```

각 회차는 고정 커밋에서 새로 만든 작업 트리에서 시작한다(앞 회차의 변경이 남지 않게).

## 5. 기록 양식

`conductor_usage.py --tsv` 가 아래 열을 쓴다. 통과 · 고정 조건 열은 사람이 채운다.

| 열 | 뜻 |
| --- | --- |
| run_id · arm · task · rep | `C1-t1-r1` · C0/C1 · 과제 · 회차 |
| requests | 모델 요청 수 |
| in_uncached · cache_write · cache_read · out | 요청별 usage 합 |
| res_* | result 줄 usage(합과 다르면 둘 다 보고) |
| cost_usd · num_turns · duration_ms · is_error | result 줄 |
| code_index_calls · delegate_calls · edits_after_delegate | 도구 호출 |
| bad_lines | 읽지 못한 줄 수(0 이 아니면 그 회차를 다시 본다) |
| (사람) pass · hidden · commit · model · cli · worker_cfg_sha256 · mcp_cfg_sha256 · notes | 통과 판정과 고정 조건 확인 |

판정 규칙(측정 전에 고정): 통과율이 C1 < C0 이면 토큰이 줄어도 채택하지 않는다(정확도 우선). 같으면 입력 토큰(캐시 구분) · 요청 수 · 재작업 · 시간 순으로 본다.

## 6. 12-04 실행: 설계를 '직접 vs 위임' 으로 바꿔 36회

### 6.1 왜 바꿨나

본 측정 전 시험 실행(version_bump, 원래 설계 C0 · C1 각 1회)에서 지휘자(claude-sonnet-5-5)는 두 조건 모두 워커에 맡기지도, `code_index` 를 부르지도 않고 파일 2개를 읽어 직접 고쳤다(16/16, 18~24초). 이 과제들에서는 C0 · C1 이 같은 행동이 되어 비교가 되지 않는다. 사용자 결정으로 바꾸는 것 하나를 '위임 여부' 로 바꿨다.

| 조건 | 지휘자 환경 |
| --- | --- |
| D0 혼자 | MCP 없음. Read · Edit · Write · Glob · Grep · `git diff/status/apply` 만. 테스트를 돌릴 수 없다 |
| D1 위임 | 위 + `delegate_code_task` · `worker_status` · `code_index`. 지시: 구현은 워커에 맡기고, 직접 편집은 같은 티켓에서 워커가 두 번 실패했을 때만. 테스트는 워커가 돌린다 |

고정: 지휘자 claude-sonnet-5-5 · Claude Code 2.1.328(`-p`, `--setting-sources project`, `--no-session-persistence`, `--max-turns 40`) · 저장소 pypa/packaging `6a69a83` · X3 packaging 6과제(탐색 세트, F1 아님) · 워커 `exp/batch-near` 의 `configs/worker.json`(H12, 미리 넣기 on) · STRATA 서버 64K · E2. 과제마다 3회, ABBA(D0 D1 D1 D0 D0 D1). 채점은 지휘자 폴더의 최종 diff 를 본체에서 `x4_grade.py`(숨은 테스트 + 회귀). 실행기는 `scripts/bench/conductor_ab/`, 원시 TSV 는 [`conductor-ab-20261204.tsv`](conductor-ab-20261204.tsv). 본체 GPU 는 critconn 세션과 합의한 뒤 09:42~12:18 에 썼다.

시험 실행에서 실행기 결함 3개를 찾아 고친 뒤 본 측정을 시작했다: 허용 도구 목록이 공백으로 쪼개져 `Bash(git apply:*)` 가 허용되지 않음, 지휘자가 워커 패치를 작업 폴더 밖 · `.git/` 에 저장해 권한에 막힘(→ `_worker/` 에 저장, 채점 diff 에서 뺌), Git Bash 에서 `':!_worker'` pathspec 실패로 빈 diff.

### 6.2 결과 (36회, 오염 검사 36/36 깨끗)

| | D0 혼자 | D1 위임 |
| --- | --- | --- |
| 통과(숨은 테스트) | **18/18** | 17/18 (metadata_extra_dupes r1 15/20) |
| 요청 수 평균 | 5.6 | 7.0 |
| 캐시 쓰기 · 캐시 읽기 · 출력 평균 | 16,426 · 201,957 · 622 | 22,544 · 282,283 · 669 |
| 가중 입력 평균 (캐시 아닌 1 · 캐시 쓰기 1.25 · 캐시 읽기 0.1) | 40,740 | 56,424 (**+38%**) |
| `total_cost_usd` 합(표시값) | 2.21 | 3.06 |
| 시간 평균 | **32초** | 466초 |
| 위임 · `code_index` 호출 | 0 · 0 | 26 · 0 |

| 과제 | D0 통과 | D1 통과 | 가중 입력 D0 → D1 | 시간 D0 → D1 (초) |
| --- | --- | --- | --- | --- |
| dg_group_names | 3 | 3 | 45,336 → 54,079 | 37 → 212 |
| marker_extras | 3 | 3 | 42,078 → 66,050 | 30 → 262 |
| metadata_extra_dupes | 3 | 2 | 58,708 → 62,509 | 46 → 835 |
| specifier_bounds | 3 | 3 | 32,466 → 66,604 | 26 → 1,126 |
| tags_platform_filter | 3 | 3 | 36,530 → 47,922 | 31 → 215 |
| version_bump | 3 | 3 | 29,322 → 41,381 | 19 → 146 |

같은 과제 · 회차 짝 18쌍 중 16쌍에서 D1 의 가중 입력이 더 컸다(중앙값 +12,976). 판정 규칙(측정 전 고정)대로 통과율이 D1 < D0 이고 토큰도 늘었으므로 **이 과제 크기에서 위임은 채택하지 않는다.**

### 6.3 읽는 법

| 관찰 | 내용 |
| --- | --- |
| 과제가 지휘자에게 작다 | D0 는 파일 2~3개를 읽고 직접 고쳐 20~45초에 모두 통과했다. 위임할 몫이 지휘자의 읽기 비용보다 작다 |
| 위임의 추가 비용 | 티켓 쓰기, 워커 diff 가 다시 문맥에 들어옴, 패치 저장 · 적용 단계 → 요청 · 캐시 읽기가 늘었다 |
| `code_index` | D1 에서도 0회. 지휘자는 Grep · Read 로 충분하다고 봤다. 이 과제에서는 색인 도구의 이득을 볼 수 없다 |
| 위임 전 확인 거절 | marker_extras 3회 모두 첫 위임 2건이 거절(rejected)됐고, 지휘자가 티켓을 고쳐 다시 맡겨 done 이 됐다(회차당 위임 2~3번) |
| 워커 뒤 지휘자 직접 편집 | specifier_bounds 3회 모두 워커가 done · 테스트 통과였는데도 지휘자가 직접 Edit 2번으로 손봤다(r3 는 두 번째 위임이 no_change). D1 시간이 가장 길었다(평균 1,126초) |
| 워커 실패 | metadata_extra_dupes r1: 워커 done · 회귀 통과였지만 숨은 테스트 15/20. 지휘자는 diff 를 반영만 했다 |

### 6.4 한계

- 지휘자 모델 하나(Sonnet 5.5). 더 비싼 지휘자(Opus)라면 같은 토큰 차이의 값이 다르고, 위임으로 넘기는 읽기의 가치도 다를 수 있다.
- 과제가 X3 탐색 세트 6개(파일 1~3개). 지휘자가 직접 하면 많이 읽어야 하는 큰 작업은 재지 않았다.
- D0 는 테스트를 못 돌렸고 D1 만 워커로 돌렸다(통과율은 D1 에 유리한 조건). 그래도 D0 가 모두 통과했다.
- 클라우드 비용은 `-p` 세션 기록의 usage 로 쟀다. 구독 사용량 한도로의 환산은 하지 않았다.
