# 채점기 무결성 점검 (2026-12-06)

외부 검토가 `scripts/bench/run_x3.py` 채점에서 두 가지를 지적했다. 둘 다 코드에서 사실로 확인했고 고쳤다(`fix(bench)` 008c364). GPU 는 쓰지 않았다.

## 1. 지적과 확인

| 지적 | 코드 | 확인 |
| --- | --- | --- |
| 일반 채점은 숨은 테스트가 전부 skip 이어도 종료 코드 0 이면 통과 | `grade()` 의 `ok = h["rc"] == 0 and g["rc"] == 0`. 통과 수 `h["passed"]` 는 기록만 하고 판정에 안 씀 | 맞음. pytest 는 전부 skip · xfail 이어도 0 을 낸다 |
| Y3 는 시간 초과 · 수집 오류도 '잡음' 으로 센다 | `grade_mutants()` 의 `killed += r["rc"] != 0` | 맞음. 종료 코드 99(시간 초과) · 2(수집 오류) · 3 · 5 도 잡음이 됐다 |
| (추가로 찾음) 모델이 루트 `conftest.py` 등을 만들 수 있다 | 편집 금지는 `tests/` 경로뿐 | 맞음. 기록상 실제로 만든 적은 없다 |

## 2. 고친 규칙

| 대상 | 예전 | 지금 |
| --- | --- | --- |
| 숨은 테스트 | 종료 코드 0 | 종료 코드 0 + `passed == 수집 수` + skip · xfail · xpass · deselected 0 (`ran_all`) |
| 회귀 테스트 | 종료 코드 0 | 종료 코드 0 + 통과 1개 이상 |
| Y3 잡음 | 종료 코드 != 0 | 종료 코드 1 + failed 1 이상 (`mutant_killed`). 그 밖 비정상 종료는 `mutant_odd` 로 따로 |
| 모델 쓰기 금지 | `tests/` | + 위치와 상관없이 `conftest.py` · `sitecustomize.py` · `usercustomize.py` · `pytest.py` · `_pytest/` · `pytest.ini` · `tox.ini` (edit_file · 마지막 답 · x4_grade) |

모델에게 주는 요약에는 skip 등 실행 안 된 수를 덧붙인다(수만, 내용은 비공개 그대로).

## 3. 검증

| 검사 | 결과 |
| --- | --- |
| `pytest tests` | 103 통과(새 `tests/test_grader_integrity.py` 17: 전부 skip · 하나 skip · xfail · 루트 conftest skip → 실패, 문법 · import 오류 돌연변이 → 잡음 아님) |
| `selftest_y.py` | x3 · Y3 항목 모두 ok |
| `validate_y.py` | Y1 · Y2 · Y4 참조 답 통과, Y3 참조 테스트 10/10 그대로 |
| 확인 못 함 | Y5 · Y6(flask): 본체에 `work/swe/pallets__flask-5014-src` 가 없어 사본을 못 만든다. 이번 수정과 무관한 환경 문제 |

## 4. 과거 기록에 미치는 영향 (원장 통과 733행)

| 대상 | 결과 |
| --- | --- |
| X3 · Y 기준선 (x3h12 23/30 · y12 24/30 등) | 바뀌지 않는다. 통과 행은 모두 숨은 테스트를 전부 통과했고 회귀도 1개 이상 통과 |
| **F1 f6 attrs_default_if_none_contract r1 · r2 · r3** | 테스트 작성(F6) 과제라 돌연변이로 채점한다. 원장 `tests_passed` 9/10 · 8/10 · 9/10 은 심은 버그 10개 중 잡은 수다(숨은 테스트 통과 수가 아니다). 예전 규칙에서는 통과로 셌고 새 규칙에서는 실패 → **F1 68/90 → 65/90 (75.6% → 72.2%)**. 실행 안 된 테스트가 문제 설계상 의도된 skip(플랫폼 조건 등)인지는 F1 내용을 보지 않는 원칙상 확인하지 않았다. 출제 쪽 확인이 필요하다 |
| y9t Y3 통과 3회(10/10) | 다시 채점하지 못했다. 원장 · 실행 기록에 편집 내용(new_string)이 저장되지 않아 쓴 테스트를 복원할 수 없다. 참고: 같은 돌연변이 10개를 참조 테스트가 새 규칙에서도 10/10 잡으므로 돌연변이 자체는 수집 오류를 내지 않는다. 시간 초과가 섞였을 가능성만 남는다. 기준선(y9 · y12)에서 Y3 는 0/5 라 기준선 수치와는 무관하다 |

원장 행은 고치지 않는다(이력 보존). 무효가 된 행은 `fix` 커밋의 `Invalidates` 에 적었다.

## 5. 남은 것

- F1 f6 의 skip 원인 확인(출제 쪽).

## 6. 12-07 후속 (GPU 없이)

| 항목 | 커밋 | 내용 |
| --- | --- | --- |
| 낡은 .pyc | 4a3d4b5 `fix` | 전체 테스트에서 돌연변이 테스트가 0/3 으로 한 번 실패(반복 7회 중 1회). 같은 초 안에 같은 크기로 바뀐 소스는 남은 .pyc 의 mtime · 크기 검사를 통과해 옛 코드가 돈다. 채점 pytest 는 이제 `__pycache__` 를 지우고 `PYTHONDONTWRITEBYTECODE=1` 로 돈다. 고친 뒤 25회 모두 통과. 과거 영향은 돌연변이 '놓침' 쪽(통과를 부풀리지 않음)이며 회차를 특정할 수 없다 |
| 편집 원문 기록 | e799a48 `feat` | `tools_r*.json` 의 edit_file 기록에 old_string · new_string 원문을 남기고, `replay_edits` 로 기록만으로 편집을 재생한다. 다음 측정부터 사후 재채점이 가능하다. 예전 기록은 원문이 없어 재생하지 않는다 |
| 보호 범위 · testing/ | d710b2b `fix` | 12-06 의 conftest 등 쓰기 금지가 워커(실사용, `deny=()`)까지 막고 있었다 → 측정에서만 막는다. 사용자 결정으로 측정의 테스트 폴더를 `tests` · `testing` 둘로 둔다(pluggy 회귀 테스트 구멍 닫음) |
| flask 원본 복원 | (저장소 밖) | 11-25 정리 때 백업 없이 지운 `work/swe/pallets__flask-5014-src` 를 사용자 승인으로 GitHub(pallets/flask)에서 다시 받아 7ee9ceb 로 고정. `selftest_y` 실패 0(Y6 숨은 14/14), `validate_y` Y5 참조 20/20 · Y6 14/14 통과 |

확인: tests 108 통과, selftest tools · edit_apply · h10 · mask · reread · run_tests 실패 0. 모델이 쓰는 `run_tests` 도구는 하네스 동작이라 .pyc 처리를 바꾸지 않았다.
