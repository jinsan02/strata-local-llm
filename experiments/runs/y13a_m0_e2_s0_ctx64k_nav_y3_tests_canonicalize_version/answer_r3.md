새 파일 `tests/test_y_canonicalize_version.py`를 작성했습니다. 58개 테스트가 모두 통과하며, 기존 테스트 79개와 합쳐 137개 전체가 통과합니다.

테스트 커버리지:
- **기본 동작**: 단순 버전, trailing zero 스트립, 여러 trailing zero
- **`strip_trailing_zero` 옵션**: `True`(기본), `False` 케이스
- **잘못된 버전 문자열**: `"foo bar baz"`, 빈 문자열 등 — 원문 반환
- **`Version` 객체 입력**: 객체 전달 시 동일 동작
- **Epoch**: `2!1.0.0` → `2!1`, epoch 없는 경우 `1.0` → `1`
- **Pre-release**: `1.0a1` → `1a1` (release의 trailing zero가 pre-release 전에도 trim됨)
- **Post-release**: `1.0.post1` → `1.post1`
- **Dev-release**: `1.0.dev1` → `1.dev1`
- **Local version**: `1.0+ubuntu` → `1+ubuntu`
- **복합 세그먼트**: epoch + pre + post + dev + local 모두 함께
- **경계 케이스**: `0`, `0.0`, `0.0.0`, `v1.0`, 내부 zero 유지 (`1.0.1.0.1`)