# 경량 코드 색인 — 지휘자와 워커 양쪽에 쓰는 검사 (12-02, 브랜치 `exp/ontology-index`)

본체 GPU 를 다른 프로젝트가 쓰는 동안(nvidia-smi 사용률 100%) 한 작업이다. 그래서 모델을 돌리지 않고 확인할 수 있는 것만 만들고, 모델 입력이 바뀌는 부분은 설정으로 꺼 두었다.

## 1. 왜 모델 도구가 아니라 하네스 · 지휘자 쪽인가

| 근거 | 내용 |
| --- | --- |
| 줄이면 정확도도 떨어졌다 | T2 `outline` · `read_symbol` 17/30 vs 21/30(입력 −37%), L2 관찰 마스킹 14/30 vs 17/30, H2a 8/30 vs 16/30 — 모두 기각 |
| 실패 원인 | x3k64h7 실패 9건 중 7건이 지시 항목 누락 · 위반, 문맥 부족이 아니었다 |
| 비싼 토큰 | 로컬 토큰은 무료. 클라우드 비용은 지휘자의 요청 수 × 대화 크기(`docs/read-batch-measure-20261126.md`) |

그래서 Module · Symbol · Test 와 관계(contains · calls · imports · verifies)를 색인으로 만들되, 모델에게 새 어휘로 주지 않고 **거절 · 경고 · 지휘자 조회**에만 쓴다.

## 2. 만든 것

| 쪽 | 파일 | 내용 | 기본값 |
| --- | --- | --- | --- |
| 공통 | `scripts/worker/symbol_index.py` (새) | 표준 라이브러리 `ast` 색인. 노드 = module · class · function · method · test(줄 범위 · 시그니처), 엣지 = contains · calls · imports · verifies(테스트 → 부르는 함수). git 기준 커밋에서 바로 읽는다 | — |
| 위임 전 | `strata_worker.precheck` | 티켓 첫 줄 `대상: 파일 · 함수()[, 새 파일: 경로]` 를 읽는다. 대상 함수가 있으면 **파일 전체 대신 함수 범위로 크기를 잰다**(큰 파일은 막지 않고 경고). 첫 줄의 함수가 없으면 경고. '새 파일' 칸의 파일은 '없는 파일'로 막지 않는다. 구현 새 파일이 있으면 R1 의 '테스트 작성' 오탐을 내지 않는다. test_cmd 가 없으면 대상 함수를 부르는 테스트를 알려 준다 | 켬 |
| 위임 뒤 | `strata_worker.scope_of` → `si.scope_check` | 기준 커밋과 작업 트리를 색인으로 비교해 **첫 줄에 없는 파일 · 첫 줄에 없는 새 정의 · 이미 같은 이름이 있는 새 함수**를 `scope_warnings` 로 돌려준다. 결과는 바꾸지 않는다(경고만) | `scope_check: on` |
| 워커 입력 | `preload_block` | 대상 함수 본문을 줄 번호와 함께 프롬프트에 미리 넣는다(합계 6,000 토큰까지) | **`preload_targets: off`** — 30회 짝 비교 전 |
| 지휘자 | MCP `code_index` · CLI | `outline`(파일의 함수 · 줄 범위) · `find` · `callers` · `tests`(pytest 노드 id) · `stats` | — |
| 지휘자 | `batch.py` | `summary.md` 에 '범위 경고' 열과 경고 목록 | — |

```text
python scripts/worker/symbol_index.py --repo C:\strata-lab outline scripts/bench/run_x3.py
python scripts/worker/symbol_index.py --repo C:\strata-lab tests precheck
```

## 3. 참고한 공개 저장소 (아이디어만, 코드는 가져오지 않음)

| 저장소 | 가져온 생각 | 안 가져온 것 · 이유 | 확인 |
| --- | --- | --- | --- |
| sunerpy/codegraph-rust | 결정적 색인, nodes · edges(contains · calls · imports) 구조 | Tree-sitter · SQLite/FTS5 — 대상이 Python 뿐이고 추적 파일이 75개라 `ast` 로 매번 만들어도 0.3초 | README · data-model 문서 확인 |
| modelcontextprotocol/servers 의 memory | entity · relation 처럼 단순한 노드 · 엣지 모양 | 영구 저장(JSONL) — 지금은 필요 없음 | 소스의 Entity · Relation 타입 확인 |
| pvnc228/local-coding-agent | 허용 목록 밖 수정 검사 → 범위 검사 | 자동 거절 · 롤백 — 워커는 이미 별도 작업 트리에서 diff 만 돌려주므로 반영 여부는 지휘자가 정한다 | 페이지 403, 설명은 확인 못 함 |
| ahwurm/localharness | 모든 도구 호출 앞 권한 게이트 | 편집 순간 범위 거절 — 모델이 받는 도구 결과가 바뀌므로 측정 전에는 넣지 않음(남은 일) | README 확인 |
| joeblackwaslike/ctx-tree | — | 도구 결과를 nodeId 로 바꿔 주기 — L2 와 같은 꼴이고, 이 모델은 "지웠다, 다시 읽어라" 안내를 따르지 않았다(14/30 vs 17/30) | README 확인 |

## 4. 검증 (GPU · 서버 없이)

| 검사 | 결과 |
| --- | --- |
| `tests/` 전체 | 53 passed (새 `test_symbol_index.py` 20개 포함) |
| `selftest_worker.py` (가짜 모델) | 9/9 통과. MCP 도구 목록 4개 · `code_index` 호출 확인을 더함 |
| 지난 워커 기록 62건 재현 — 위임 전 확인 | 예전(main)과 막힘 · 경고 개수가 모두 같다(달라진 티켓 0) |
| 지난 diff 16건 재현 — 범위 검사 | 처음엔 1건 경고: `route_summary.py::load ↔ reports/figures/plots.py::load` — 하는 일이 다른 오탐. 짧은 일반 이름(밑줄 없고 8자 미만)은 중복으로 보지 않게 고친 뒤 0건 |
| R3(11-26) 재현 | `run_x3.py` 파일 전체 약 35,989 토큰이라 막혔던 티켓이, 첫 줄에 `safe_grade()` 를 적으면 함수 범위 약 198 토큰으로 통과(경고 붙음) |
| 색인 시간 | 기준 커밋 0.32초 · 작업 트리 0.36초(추적 파일 75개). 처음엔 작업 트리를 통째로 걸어 git 이 추적하지 않는 폴더의 .py 까지 약 5,000개를 읽느라 33초 → `git ls-files` 로, 커밋 읽기는 파일마다 `git show` 2.1초 → `cat-file --batch` 하나로 고침 |
| 지휘자 읽기 | outline 길이 / 파일 길이: `run_x3.py` 3,493 / 96,489자(3.6%), `strata_worker.py` 6.7%, `batch.py` 3.4%, `tools/repo.py` 18.7% |

지난 티켓 62건 중 첫 줄(`대상:`)을 쓴 것은 0건이다(규칙은 11-30 에 생김). 그래서 '첫 줄에 없는 파일 · 새 정의' 경고는 실제 기록으로는 아직 재 보지 못했고, 단위 테스트로만 확인했다.

## 5. 한계와 남은 일

| 항목 | 내용 | 할 때 |
| --- | --- | --- |
| 실사용 수치 | 첫 줄을 쓴 배치 티켓으로 범위 경고가 실제로 몇 건 잡히는지, 오탐이 몇 건인지 | 다음 배치 위임 때 (GPU 필요) |
| 대상 미리 넣기 | `preload_targets: on` 으로 X3 30회 짝 비교(읽기 호출 · 입력 토큰 · 통과 수). 큰 파일 티켓이 precheck 를 통과해도 모델이 파일을 넘겨 읽다 한도에 닿을 수 있어서, 통과만으로는 이득이 없다 | GPU 가 빌 때 |
| 줄 안 중복 | 이름 검사라 R2 같은 '같은 정규식을 세 파일에 따로 쓰기'는 못 잡는다 | 필요해지면 본문 유사도 |
| 편집 순간 게이트 | 첫 줄 밖 파일 편집을 `edit_file` 단계에서 거절(localharness 식) — 모델 입력이 바뀌므로 측정 대상 | 미리 넣기 측정 뒤 |
| 지휘자 쪽 효과 | outline 으로 읽기를 줄이는 효과는 길이 비율뿐이다. 실제 세션 토큰은 재지 않았다 | 다음 실사용 세션 |
