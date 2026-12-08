새 테스트 파일 `tests/test_t4_config_namespace.py` 를 만들었다.

**수정 내용 요약:**

- **`get_namespace` 테스트 (6개)**: 접두사 일치 키만 필터링(다른 위치에 접두사가 있는 키 제외), `lowercase` 옵션(기본 True), `trim_namespace` 옵션(기본 True), 빈 결과 반환, 기본 파라미터 검증
- **`from_mapping` 테스트 (6개)**: mapping 인자에서 대문자 키만 추가, kwargs 에서 대문자 키만 추가, mapping+kwargs 조합, None mapping 처리, 빈 호출, 기존 키 덮어쓰기, 모두 `True` 반환 확인

기존 파일(`src/flask/config.py`, `tests/test_config.py`)은 수정하지 않았다.