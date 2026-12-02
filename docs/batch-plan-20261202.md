# 배치 묶음 점검 — 시작 전 겹침 · 끝난 뒤 차례 적용 (12-02, 브랜치 `exp/batch-plan`)

Gemini 아이디어 3번(티켓끼리 같은 파일을 고치면 반영 때 충돌한다)을 지휘자 쪽 도구로 만든 것이다. 본체 GPU 를 다른 프로젝트가 쓰는 동안이라 모델 · 서버를 부르지 않고 확인할 수 있는 부분만 만들었다. 워커 입력은 바뀌지 않는다.

## 1. 왜 필요한가

| 문제 | 지금까지 |
| --- | --- |
| 워커는 티켓마다 **기준 커밋에서 새 작업 트리**를 만든다 | 같은 파일을 고치는 티켓 둘은 서로의 변경을 모른다. 각각은 done 이어도 함께 반영하면 충돌할 수 있다 |
| 반영(git apply)은 지휘자가 검토 뒤 직접 한다 | 충돌은 반영 단계에서야 드러나고, 어느 티켓 때문인지 지휘자가 diff 를 읽어 찾아야 했다 |
| 지휘자 요청 수가 클라우드 비용이다(`docs/read-batch-measure-20261126.md`) | 충돌을 푸는 왕복이 요청을 늘린다 |

## 2. 만든 것 (`scripts/worker/batch.py`)

| 언제 | 무엇 | 결과 |
| --- | --- | --- |
| 시작 전 | 티켓의 `files` 칸과 첫 줄(`대상: 파일 · 함수()[, 새 파일: 경로]`)로 손댈 파일 · 함수를 모아 짝마다 비교 | `high` = 같은 함수, 또는 한쪽이 함수를 안 적은 같은 파일. `file` = 같은 파일의 다른 함수. 범위를 모르는 티켓(files · 첫 줄 둘 다 없음)도 따로 적는다 |
| 시작 전 | `--plan` | 돌리지 않고 위 점검만 JSON 으로 출력. 워커 · 서버 · GPU 를 부르지 않는다 |
| 시작 전 | `--strict` | `high` 가 하나라도 있으면 돌리지 않는다(종료 코드 2). `--detach` 와 같이 쓰면 분리 실행 전에 거절한다 |
| 끝난 뒤 | done 티켓 diff 를 기준 커밋의 임시 작업 트리에 **번호 순서대로** `git apply --check` → `git apply` | 막힌 티켓은 이름과 git 메시지 첫 줄을 적고 건너뛴 뒤 다음 티켓을 계속 본다. 모두 들어가면 `all.diff`(합본) 를 쓴다. 기준 커밋이 여럿이면 합본을 만들지 않는다 |
| 끝난 뒤 | `--check-dir <배치 폴더>` | 지난 배치를 다시 점검(apply.json · all.diff 갱신). 충돌이 있으면 종료 코드 1 |
| 요약 | `summary.md` 의 `## 묶음 점검` 절, `plan.json` · `apply.json` | 결과(상태 · diff)는 바꾸지 않는다. 점검만 한다 |

```text
python scripts/worker/batch.py TICKETS.json --plan
python scripts/worker/batch.py TICKETS.json --detach --strict --id b2
python scripts/worker/batch.py --check-dir work/worker/batch/rb1
```

`file` 수준(같은 파일의 다른 함수)은 막지 않는다. git 은 떨어진 덩어리를 대개 함께 적용하고, 실제로 충돌하는지는 끝난 뒤 점검이 알려 준다.

## 3. 검증 (GPU · 서버 없이)

| 검사 | 결과 |
| --- | --- |
| `tests/` 전체 | 57 passed (새 `test_batch_plan.py` 4개: 겹침 수준 · 경로 정규화 · 깨끗한 차례 적용과 all.diff · 충돌 티켓 이름) |
| 지난 배치 rb1(11-26, 티켓 6 · done 4) | done diff 4개가 기준 b1e1b38 에 차례로 모두 들어감, all.diff 생성. 이 합본은 지금 main 에는 안 들어간다 — 그 변경이 이미 반영돼 있기 때문(예상대로) |
| 지난 배치 pilot | done 0(둘 다 no_change) → 점검할 diff 없음 |
| 예시 티켓 4개 `--plan` | `run_x3.py` 의 `safe_grade()` 를 둘이 고치는 짝 1개를 high, 같은 파일의 다른 함수 2쌍을 file 로 냄. `--strict` 종료 코드 2, 배치 폴더 만들지 않음 |
| 임시 작업 트리 정리 | 점검 뒤 `git worktree list` 에 남지 않음(테스트로 확인) |

## 4. 한계와 남은 일

| 항목 | 내용 | 할 때 |
| --- | --- | --- |
| 실사용 수치 | 지난 배치는 티켓끼리 파일이 겹친 적이 없어 충돌 · high 를 실제 기록으로는 아직 못 봤다(단위 테스트로만 확인) | 첫 줄 배치 측정 때 같이(GPU 시간, critconn 과 맞춘 뒤) |
| 몇 티켓부터 이득인가 | 티켓 2 · 3 · 5개 배치에서 지휘자 요청 수 · 대화 크기를 직접 위임과 비교 | 같은 측정 |
| 충돌 뒤 자동 재위임 | 막힌 티켓을 앞 티켓 반영본 기준으로 다시 맡기기 — 워커 시간을 더 쓰므로 수치를 본 뒤 정한다 | 측정 뒤 |

## 5. 12-03 보강: 합본 무결성 (브랜치 `exp/batch-integrity`, P0)

리뷰에서 나온 문제: done 티켓의 diff 파일이 없거나 비면 `empty` 로 넘어가 성공처럼 합본이 나왔고, 재검사가 실패해도 지난 `all.diff` 가 그대로 남았다.

| 바뀐 점 | 내용 |
| --- | --- |
| 지난 합본 무효화 | 점검을 시작하면 `all.diff` 를 먼저 지운다(`invalidated_previous`) |
| 실패로 치는 것 | done 인데 diff 파일 없음(`missing`) · 비어 있음(`empty`) · base_commit 없음(`no_base`) · 충돌(`conflict`) · `git apply` · `worktree add` · `add -N` · `diff` 실패, 기준(repo · base) 여럿 |
| 발행 | 모두 통과하고 기준이 하나일 때만 `all.diff.part-<pid>` 에 쓴 뒤 `os.replace` 로 교체. `git add -N` · `git diff` 종료 코드를 확인한다 |
| 결과 | `apply.json` = `{ok, reasons, groups, tickets, all_diff, invalidated_previous}`. `--check-dir` 는 `ok` 가 아니면 종료 코드 1, 폴더가 없어도 1 |
| done 0건 | 실패가 아니다(`ok`, 종료 코드 0). 합본은 없고 지난 합본도 지운다 |

| 검사 | 결과 |
| --- | --- |
| `tests/` 전체 | 65 passed (배치 테스트 12개: 정상 LF 합본 · 충돌 · 재검사 삭제/비움/충돌 3가지 · CLI 0/1 · 기준 둘 · 없는 base · done 0 · 없는 폴더) |
| 같은 테스트를 5d6d2d7 의 batch.py 로 | 10 failed (반환 모양이 바뀐 탓도 섞여 있어, 아래 실데이터 재현으로 따로 확인) |
| rb1 복사본에서 03 diff 를 지우고 재검사 | 예전: 종료 코드 0, `all.diff` 있음(03 이 빠진 합본). 지금: 종료 코드 1, `all.diff` 없음, 이유 `03-h8_gate: missing` |
| 원래 작업 트리 | 점검 뒤 `git status` 깨끗함(테스트로 확인). 패치는 임시 작업 트리에만 적용 |

## 6. 12-03 보강: 배치 겹침도 함수 ID 로 (브랜치 `exp/batch-scope-ids`, P1 연결)

`exp/batch-integrity`(P0) 위에 `exp/symbol-id`(P1)를 합친 뒤, 배치의 `ticket_scope` · `plan` 이 워커와 같은 규칙(`si.parse_ticket` · `si.resolve_in_file`)을 쓰게 했다.

| 바뀐 점 | 내용 |
| --- | --- |
| 변경 범위 | 첫 줄이 있으면 첫 줄(대상 · 새 파일)이 변경 범위다. files 의 나머지는 읽기만 하는 참고 파일이라 겹침으로 치지 않는다(`read_only`). 첫 줄이 없으면 files 전체를 파일 단위로 본다(예전과 같음) |
| 함수 비교 | 이름을 각 티켓 기준 커밋의 색인에서 `경로::클래스.함수` 로 바꿔 비교한다. `A.work()` 와 `work()` 가 같은 함수로 유일하게 풀리면 **high** |
| 판정 보류 | 짧은 이름의 후보가 여럿이고 그 후보가 상대 티켓이 가리킬 수 있는 함수와 겹치면 **hold**(겹침 없음이 아니다). 기준 커밋이 다르면 다른 함수여도 hold, 로컬 git 이 아니라 색인을 못 하면 같은 짧은 이름을 hold |
| file | 같은 기준 커밋에서 서로 다른 함수로 확인된 것만 |
| --strict | 예전처럼 high 만 막는다(종료 코드 2). hold 는 `plan.json` · `summary.md` 에 이유와 함께 적는다 |

| 검사 | 결과 |
| --- | --- |
| `tests/` 전체 (이 브랜치) | 82 passed. 새 배치 테스트 5개 — 짧은 이름 · 클래스 이름이 같은 함수면 high, 동명 후보면 hold, 확인된 다른 함수는 file, 읽기 전용 files 는 겹침 아님, 기준 커밋이 다르면 hold, `--plan --strict` 종료 코드(hold 0 · high 2) |
| 같은 테스트를 P0 의 batch.py(5ce4b7d)로 | 6 failed / 11 passed |
| 예시 티켓 5개 `--plan`(실제 저장소) | `run_x3.py` 의 `safe_grade()` 짝 high 1, 다른 함수 file 2. `tools/repo.py` 를 읽기만 하는 티켓과 고치는 티켓은 겹침 없음(예전 규칙이면 high) |
