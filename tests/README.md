# tests — 훅 · 공용 도구 · 워커 규칙 단위 테스트

GPU·네트워크·모델 없이 돈다. CI 와 같은 조건이다.

```powershell
C:\ProgramData\anaconda3\envs\strata_local_llm\python.exe -m pytest tests -q -p no:cacheprovider
```

| 파일 | 대상 |
| --- | --- |
| `test_hooks.py` | 커밋 메시지 규칙, pre-commit 경로 검사, 원장 append-only |
| `test_repo_error_type.py` | 원장 note 의 `error_type` 읽기 · '통과' 판정(`tools/repo.py`) |
| `test_route_summary.py` | 워커 위임 기록 `route.jsonl` 집계(`scripts/worker/route_summary.py`) |
| `test_worker_precheck.py` | 워커 위임 전 확인 · 지휘자 넘기기 규칙(`scripts/worker/strata_worker.py`, git 만 필요) |
| `test_symbol_index.py` | 경량 코드 색인 · 티켓 첫 줄 읽기 · 함수 범위 크기 · 위임 뒤 범위 검사 · 대상 미리 넣기, 12-03 함수 ID · 호출 해석(확정 · 후보) · 줄 단위 변경 대조 · files 와 첫 줄 정규화(`scripts/worker/symbol_index.py`, git 만 필요) |
| `test_batch_plan.py` | 배치 묶음 점검: 시작 전 티켓 겹침(high · hold · near · file) · 끝난 diff 차례 적용과 충돌 티켓 · all.diff(`scripts/worker/batch.py`, git 만 필요) |
| `test_conductor_usage.py` | 지휘자 세션 기록(stream-json) 요약 — 요청 수 · 캐시 구분 토큰 · 재작업(`scripts/bench/conductor_usage.py`, 가짜 기록만) |

테스트를 통과시키려고 테스트를 약하게 고치지 않는다.
