수정이 완료되었습니다.

**수정 요약:**
1. `src/packaging/dependency_groups.py`에 `InvalidGroupName` 예외 클래스 추가 (`ValueError` 하위 클래스)
2. `__all__`에 `InvalidGroupName` 추가
3. `utils._validate_regex` import 추가 (새 정규식 생성 금지)
4. `DependencyGroupResolver.__init__`에서 호출되는 `_normalize_group_names`에 그룹 이름 유효성 검사 추가 (기존 `DuplicateGroupNames` 등 오류와 같은 `_ErrorCollector` 방식으로 보고)
5. `DependencyGroupResolver.lookup()`에 유효성 검사 추가 (단일 `InvalidGroupName` 예외 던지기)
6. `DependencyGroupResolver.resolve()`에 유효성 검사 추가 (단일 `InvalidGroupName` 예외 던지기)