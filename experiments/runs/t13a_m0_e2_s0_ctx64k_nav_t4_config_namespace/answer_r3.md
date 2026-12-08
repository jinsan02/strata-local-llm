새 파일 `tests/test_t4_config_namespace.py`를 만들었습니다. 15개 테스트 함수를 포함하며, 기존 코드에서 모두 통과합니다:

- **`test_get_namespace_basic`**: 접두사 일치로 키 필터링 (다른 위치의 접두사는 제외)
- **`test_get_namespace_excludes_non_matching_prefix`**: 접두사로 시작하지 않는 키는 제외
- **`test_get_namespace_lowercase_true/false`**: `lowercase` 옵션 기본값 `True`와 `False` 동작
- **`test_get_namespace_trim_namespace_true/false`**: `trim_namespace` 옵션 기본값 `True`와 `False` 동작
- **`test_get_namespace_all_options`**: 모든 옵션 조합 테스트
- **`test_get_namespace_empty`**: 매칭 키 없을 때 빈 dict 반환
- **`test_get_namespace_empty_namespace`**: 빈 접두사로 모든 키 매칭
- **`test_from_mapping_with_dict`**: 매핑에서 대문자 키만 받기
- **`test_from_mapping_with_kwargs`**: 키워드 인자에서 대문자 키만 받기
- **`test_from_mapping_with_dict_and_kwargs`**: dict + kwargs 병합, 대문자만
- **`test_from_mapping_returns_true`**: 항상 `True` 반환
- **`test_from_mapping_empty`**: 인자 없이 호출 시 아무 변화 없음
- **`test_from_mapping_none_mapping`**: `None` 매핑 + kwargs만 전달