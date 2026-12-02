# 지휘자 code_index A/B 측정 준비 (12-03, 미실행)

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
