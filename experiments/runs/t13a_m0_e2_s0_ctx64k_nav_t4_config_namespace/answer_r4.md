테스트 파일 `tests/test_t4_config_namespace.py`를 새로 만들었고, 14개 테스트가 모두 통과했다. 기존 테스트도 31개 전체 통과.

**만든 테스트 요약:**

- **`get_namespace` (7개 테스트)**: 접두사로 시작하는 키만 선택, 다른 위치의 키는 제외, `lowercase` 기본값 True/False, `trim_namespace` 기본값 True/False, 옵션 조합, 일치 키 없음, 부분 일치 제외
- **`from_mapping` (5개 테스트)**: 매핑 딕셔너리 전달 시 대문자 키만 추가, 키워드 인자 전달 시 대문자 키만 추가, 매핑+kwargs 동시 전달, 반환값 항상 True, None 매핑 처리, 빈 호출 시 config 변경 없음