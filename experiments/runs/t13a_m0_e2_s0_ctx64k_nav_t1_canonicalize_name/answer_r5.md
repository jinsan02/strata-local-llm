테스트 파일 `tests/test_t1_canonicalize_name.py`를 생성했고, 모든 74개 테스트가 통과했습니다.

**테스트 항목 요약:**

1. **`canonicalize_name` 기본 동작**
   - 대소문자 변환 (`Django` → `django`)
   - `_`, `.`, `-` 구분자 정규화 (모두 `-`로)
   - 연속 구분자/하이픈 축약 (`a--b` → `a-b`)
   - 선행/후행 하이픈은 그대로 유지 (`-name-` → `-name-`)
   - 선행/후행 `_`나 `.`도 `-`로 변환

2. **`canonicalize_name(validate=True)`**
   - 유효한 이름은 통과 (`Django`, `my_pkg`, `a..b` 등)
   - 선행/후행 `_`, `.`, `-`는 `InvalidName` 예외
   - 빈 문자열, `-`만, `_`만 등도 예외
   - 중간에 연속 구분자는 허용 (`a..b`, `a__b`)

3. **`is_normalized_name`**
   - `[a-z0-9]+(?:-[a-z0-9]+)*` 패턴 일치 여부
   - 대문자, `_`, `.`, 선행/후행 `-`, 연속 `-`는 `False`
   - `canonicalize_name` 결과물은 항상 `True`
   - `-not-legal` 같이 round-trip 되더라도 유효하지 않은 이름은 `False`