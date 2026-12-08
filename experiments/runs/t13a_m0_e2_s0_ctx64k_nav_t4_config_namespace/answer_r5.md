새 파일 `tests/test_t4_config_namespace.py`를 생성했다.

테스트 내용:
- **`get_namespace`**: 기본 옵션(lowercase=True, trim_namespace=True)으로 접두사 일치 키만 반환, 접두사가 아닌 키는 제외
- **`get_namespace` with `trim_namespace=False`**: 전체 키 유지 (하지만 lowercase=True이므로 소문자 변환)
- **`get_namespace` with `lowercase=False`**: 키 대소문자 유지
- **`get_namespace` with both flags False**: 전체 키, 대소문자 유지
- **`get_namespace` with no matches**: 빈 딕셔너리 반환
- **`from_mapping`**: 대문자 키만 추가, 소문자/혼합 대소문자 키는 무시
- **`from_mapping` with kwargs**: 키워드 인자도 대문자만 추가
- **`from_mapping` return value**: 항상 `True` 반환
- **`from_mapping` mapping + kwargs 병합**: 둘 다 대문자만 추가