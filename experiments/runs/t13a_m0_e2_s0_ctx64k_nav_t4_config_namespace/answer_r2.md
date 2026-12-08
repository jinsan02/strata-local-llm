### 변경 내용 요약

새 파일 `tests/test_t4_config_namespace.py`를 만들었습니다. 다음 두 메서드의 동작을 검증하는 14개 테스트를 포함합니다:

**`get_namespace` (7개 테스트)**
- 기본 옵션(`lowercase=True`, `trim_namespace=True`)으로 접두사 매칭 및 키 변환
- `lowercase=False` 시 원본 대문자 유지
- `trim_namespace=False` 시 전체 키 유지 (기본 lowercase 적용)
- 두 플래그 모두 `False`인 경우
- 접두사와 매칭되지 않는 키는 제외됨 (다른 위치에 접두사가 있거나 접두사 일부만 매칭되는 경우)
- 매칭되는 키가 없을 때 빈 딕셔너리 반환
- 기본값 확인

**`from_mapping` (7개 테스트)**
- dict 인자: 대문자 키만 추가, 소문자/혼합 케이스 키는 무시
- 키워드 인자: 대문자 키만 추가
- dict + kwargs 동시 사용
- 항상 `True` 반환
- 인자 없음 (empty)
- `mapping=None` + kwargs
- 대문자만 아닌 키(혼합 케이스, 소문자)가 모두 무시됨