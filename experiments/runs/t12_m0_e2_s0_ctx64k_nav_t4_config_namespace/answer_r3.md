새 파일 `tests/test_t4_config_namespace.py`를 만들었습니다.

**`get_namespace` 테스트 (7개):**
- 기본 옵션 (`lowercase=True`, `trim_namespace=True`) — 문서의 예제와 동일
- `trim_namespace=False` — 전체 키 유지
- `lowercase=False` — 원본 대소문자 유지
- 둘 다 `False`
- 접두사가 키 중간에 있는 경우 제외 (예: `PREFIX_FOO`는 `FOO_` 네임스페이스에 포함 안 됨)
- 일치하는 키 없는 경우 빈 딕셔너리 반환
- 빈 네임스페이스 문자열 — 모든 키 매칭

**`from_mapping` 테스트 (6개):**
- 딕셔너리 인자 — 대문자 키만 추가
- 소문자 키는 무시됨
- 키워드 인자 — 대문자 키만 추가
- mapping + kwargs 병용
- `mapping=None` + kwargs만
- 항상 `True` 반환
- 대소문자 섞인 kwargs — 대문자만 추가