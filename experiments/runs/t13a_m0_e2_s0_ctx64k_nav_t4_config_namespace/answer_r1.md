새 파일 `tests/test_t4_config_namespace.py`를 만들었습니다. 기존 테스트와 함께 전체 36개 테스트가 모두 통과합니다.

**테스트 내용 요약:**

**`get_namespace` (11개 테스트):**
- 접두사로 시작하는 키만 선택 (다른 위치에 접두사가 있으면 제외)
- `lowercase=True`(기본값): 결과 키를 소문자로 변환
- `lowercase=False`: 원래 케이스 유지
- `trim_namespace=True`(기본값): 접두사 제거
- `trim_namespace=False`: 전체 키 유지
- 옵션 조합 테스트
- 값은 변경 없이 그대로 전달

**`from_mapping` (8개 테스트):**
- 대문자 키만 config에 추가 (소문자/혼합 케이스 키는 무시)
- `mapping` 인자와 키워드 인자 모두 지원
- kwargs가 mapping의 중복 키를 덮어씀
- `None` mapping 허용
- 항상 `True` 반환