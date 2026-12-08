새 파일 `tests/test_t5_config_prefixed_env.py`를 생성했고, 다음 10개 테스트 함수를 포함한다:

1. `test_from_prefixed_env_basic` — 기본 `FLASK_` 접두사 환경 변수 로드
2. `test_from_prefixed_env_custom_prefix` — 사용자 정의 접두사 (`MYAPP_`)
3. `test_from_prefixed_env_json_types` — JSON 타입 해석 (숫자, 부동소수, 불, 목록, 객체, null)
4. `test_from_prefixed_env_invalid_json_stays_string` — JSON 해석 실패 시 문자열 유지
5. `test_from_prefixed_env_custom_loads` — 사용자 `loads` 함수 적용
6. `test_from_prefixed_env_custom_loads_exception` — 사용자 `loads` 예외 시 문자열 유지
7. `test_from_prefixed_env_nested_keys` — `__` 구분 중첩 키로 dict 생성
8. `test_from_prefixed_env_nested_existing_dict` — 기존 dict 유지 (덮어쓰지 않음)
9. `test_from_prefixed_env_sorted_order` — 키 정렬 순서 로드
10. `test_from_prefixed_env_ignores_non_prefixed` — 접두사 없는 환경 변수 무시