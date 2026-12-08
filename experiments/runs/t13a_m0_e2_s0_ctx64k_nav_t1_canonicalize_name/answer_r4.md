`tests/test_t1_canonicalize_name.py` 파일을 새로 만들었습니다. 다음 내용을 포함합니다:

- **`TestCanonicalizeNameBasic`**: 대소문자 변환, `_`/`.`/`-` 구분자 정규화, 연속 구분자 축약 테스트
- **`TestCanonicalizeNameValidate`**: `validate=True` 시 유효한 이름은 통과, invalid name(공백, 특수문자 등)은 `InvalidName` 예외 발생 테스트
- **`TestIsNormalizedName`**: 정규화된 이름(소문자, 하이픈 구분자, 양끝 알파벳/숫자)은 `True`, 대문자/underscore/도트/연속 하이픈/앞뒤 하이픈은 `False` 테스트, 그리고 `canonicalize_name` 결과와 `is_normalized_name`의 roundtrip 검증

61개 테스트 모두 통과 확인했습니다.