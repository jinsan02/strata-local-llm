수정 완료. 요약:

- `src/packaging/utils.py`에 `_normalize_platform()` 헬퍼 함수 추가 (`.`, `-`, 공백 → `_` + 소문자)
- `parse_wheel_filename()`에 키워드 전용 인자 `platforms: Iterable[str] | None = None` 추가
- `platforms`가 `None`이 아니면 `str`인 경우 `TypeError` 던지고, iterable을 정규화한 집합과 태그의 플랫폼을 비교. `any` 플랫폼 태그는 항상 통과
- 기존 동작은 모두 그대로 유지