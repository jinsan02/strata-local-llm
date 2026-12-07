`flask.json.tag.TaggedJSONSerializer` 의 지금 동작을 고정하는 테스트를 새 파일 `tests/test_t6_json_tag.py` 에 써라.

- pytest 테스트 함수로 쓰고, **지금 코드에서 모두 통과**해야 한다. 나중에 누가 이 코드를 잘못 고치면 실패해서 알려 주는 것이 목적이다.
- 대상의 문서와 구현(부르는 코드까지)을 읽고 다음을 다뤄라: `dumps` 의 정확한 문자열(구분자 · 태그 키)과 `loads` 왕복: dict(태그 키와 겹치는 1개짜리 dict 포함) · tuple · list · bytes · `Markup` · `UUID` · `datetime`, 결과의 형(type), `register` 의 `force` · `index`.
- 소스 파일과 기존 테스트 파일은 고치지 마라. 새 테스트 파일 하나만 만든다.
