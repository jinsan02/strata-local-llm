새 테스트 파일 `tests/test_t4_config_namespace.py`를 생성했습니다.

**다루는 내용:**

**`Config.get_namespace`:**
- `test_basic_namespace_filtering`: 접두사로 시작하는 키만 포함, 다른 위치의 접두사는 제외
- `test_namespace_not_at_start_is_excluded`: 접두사가 키 중간에 있으면 제외
- `test_lowercase_true_default`: `lowercase=True` (기본값) — 결과 키가 소문자로 변환
- `test_lowercase_false`: `lowercase=False` — 원래 케이스 유지
- `test_trim_namespace_true_default`: `trim_namespace=True` (기본값) — 접두사 제거
- `test_trim_namespace_false`: `trim_namespace=False` — 접두사 유지
- `test_trim_namespace_false_lowercase_false`: 두 옵션 모두 False — 키 변경 없음
- `test_empty_namespace`: 빈 접두사 — 모든 키 포함 (변환 적용)
- `test_no_matching_keys`: 일치 키 없음 — 빈 딕셔너리 반환
- `test_namespace_with_trailing_underscore`: 접두사가 키 전체인 경우 제외

**`Config.from_mapping`:**
- `test_uppercase_keys_only`: 대문자 키만 추가, 소문자 키 무시
- `test_mixed_case_keys_ignored`: 혼합 케이스 키 무시
- `test_kwargs_are_accepted`: 키워드 인자도 처리 (대문자만)
- `test_mapping_and_kwargs_combined`: 매핑과 kwargs 함께 처리
- `test_kwargs_override_mapping`: kwargs가 매핑의 같은 키 값을 덮어씀
- `test_returns_true`: 항상 `True` 반환
- `test_none_mapping`: `None` 매핑 허용
- `test_empty_mapping`: 빈 매핑 허용
- `test_keys_with_numbers`: 숫자+대문자 키 통과 (`isupper`)
- `test_keys_with_underscores`: 언더스코어 포함 대문자 키 통과
- `test_all_lowercase_ignored`: 완전 소문자 키 무시
- `test_single_letter_uppercase`: 단일 대문자 키 허용