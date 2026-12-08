새 파일 `tests/test_t1_canonicalize_name.py`를 만들고 55개 테스트를 추가했습니다. 기존 테스트 50개와 합쳐 105개 모두 통과합니다.

**테스트 내용 요약:**

| 클래스 | 항목 |
|---|---|
| `TestCanonicalizeNameCase` | 대소문자 변환 (대문자 → 소문자, 혼합, 이미 소문자, 숫자 보존) |
| `TestCanonicalizeNameSeparators` | `_`·`.` → `-` 변환, 여러 구분자, 선행/후행 구분자 |
| `TestCanonicalizeNameHyphens` | 연속 하이픈 축약 (`--` → `-`) |
| `TestCanonicalizeNameValidate` | `validate=True` 시 유효/무효 이름 검사 (빈 문자열, 선행/후행 하이픈·점·밑줄, 공백, 특수문자, 비ASCII) |
| `TestIsNormalizedName` | 정규화 이름 판정: 소문자·하이픈은 True, 대문자·밑글·점은 False |
| `TestIsNormalizedNameBoundaries` | 선행/후행 하이픈은 정규화 이름이 아님 (문서 예시 포함) |
| `TestIsNormalizedNameConsecutiveHyphens` | 연속 하이픈은 정규화 이름이 아님 |
| `TestIsNormalizedNameEdgeCases` | 빈 문자열, 단일 문자, 단일 하이픈 등 경계 케이스 |
| `TestCanonicalizeNameRoundTrip` | `canonicalize_name` 결과의 `is_normalized_name` 라운드트립 검증 |