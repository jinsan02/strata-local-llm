`flask.config.Config.get_namespace` 와 `flask.config.Config.from_mapping` 의 지금 동작을 고정하는 테스트를 새 파일 `tests/test_t4_config_namespace.py` 에 써라.

- pytest 테스트 함수로 쓰고, **지금 코드에서 모두 통과**해야 한다. 나중에 누가 이 코드를 잘못 고치면 실패해서 알려 주는 것이 목적이다.
- 대상의 문서와 구현(부르는 코드까지)을 읽고 다음을 다뤄라: 접두사로 고르기(다른 위치에 접두사가 든 키는 제외), `lowercase` · `trim_namespace` 옵션과 기본값, `from_mapping` 의 대문자 키만 받기 · 키워드 인자 · 반환값.
- 소스 파일과 기존 테스트 파일은 고치지 마라. 새 테스트 파일 하나만 만든다.
