기존 `tests/test_utils.py` 에서는 `canonicalize_name` 와 `is_normalized_name` 를 import 만 하고 있고, 실제 테스트 함수는 없는 것 같다. 새 파일 `tests/test_t1_canonicalize_name.py` 에 모든 테스트를 작성했다.

수정 내용 요약:
- 새 파일 `tests/test_t1_canonicalize_name.py` 생성
- `canonicalize_name` 테스트: 대소문자 변환, `_`/`.` → `-` 변환, 연속 구분자 축소, `validate=True/False` 동작, 유효하지 않은 이름 처리
- `is_normalized_name` 테스트: 정규화된 이름(True), 대문자/하이픈 양끝/연속 하이픈/underscore/dot/빈 문자열(False), canonicalize_name 와의 roundtrip 관계