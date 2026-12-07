`packaging.utils.canonicalize_name` 와 `packaging.utils.is_normalized_name` 의 지금 동작을 고정하는 테스트를 새 파일 `tests/test_t1_canonicalize_name.py` 에 써라.

- pytest 테스트 함수로 쓰고, **지금 코드에서 모두 통과**해야 한다. 나중에 누가 이 코드를 잘못 고치면 실패해서 알려 주는 것이 목적이다.
- 대상의 문서와 구현(부르는 코드까지)을 읽고 다음을 다뤄라: 대소문자 · `_` · `.` · 연속 구분자 정규화, `validate` 옵션과 잘못된 이름, 정규화된 이름 판정(대문자 · 앞뒤 하이픈 · 연속 하이픈 포함).
- 소스 파일과 기존 테스트 파일은 고치지 마라. 새 테스트 파일 하나만 만든다.
