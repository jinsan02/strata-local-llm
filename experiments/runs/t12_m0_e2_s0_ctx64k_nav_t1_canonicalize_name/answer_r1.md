테스트 파일 `tests/test_t1_canonicalize_name.py` 를 새로 만들었다. 주요 내용:

1. **대소문자**: `canonicalize_name("Django") == "django"` 등 대문자가 소문자로 변환됨을 검증.
2. **구분자 정규화**: `_`, `.`, `-` 가 모두 `-` 로 통일되고, 연속 구분자(`__`, `..`, `--`) 는 하나로 축소됨을 검증.
3. **`validate` 옵션**:
   - 유효한 이름(`foo`, `foo-bar`, `123foo` 등) 은 `validate=True` 에서 통과.
   - 무효한 이름(공백, `.foo`, `foo-`, 빈 문자열 등) 은 `validate=True` 에서 `InvalidName` 예외.
   - `validate=False` (기본값) 에서는 무효한 이름도 단순히 정규화만 하고 예외를 던지지 않음(리드/트레일링 하이픈 유지).
4. **`is_normalized_name`**:
   - 정규화된 이름(`foo`, `foo-bar`) 은 `True`.
   - 대문자, `_`, `.`, 연속 하이픈, 리드/트레일링 하이픈이 있으면 `False`.
   - `canonicalize_name(name) == name` 일 때만 `True` 인 라운드트립 성질 검증.
   - `_not_legal` → `-not-legal` 로 정규화되지만, 리드 하이픈 때문에 `is_normalized_name("-not-legal")` 은 `False`.