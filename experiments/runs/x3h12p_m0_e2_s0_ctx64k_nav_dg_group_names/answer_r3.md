수정 내용을 요약하면:

1. **`InvalidGroupName` 예외 추가**: `ValueError` 하위 클래스로 `packaging/dependency_groups.py`에 정의하고 `__all__` 에 등록했다.
2. **`_validate_regex` 임포트**: `packaging/utils.py`의 핵심 메타데이터 `Name` 필드 검증 정규식(`_validate_regex`)을 임포트해 재사용했다. 새 정규식을 만들지 않았다.
3. **`DependencyGroupResolver.__init__`**: `_normalize_group_names()` 에서 각 그룹 이름 키를 `_validate_regex.fullmatch()` 로 검사해 틀리면 `_ErrorCollector` 에 `InvalidGroupName` 을 쌓는다. `errors.finalize()` 가 기존 오류(중복 이름 등)와 **한꺼번에** 보고한다. 메시지에는 `repr` 형태가 포함된다.
4. **`lookup()` / `resolve()`**: 정규화(`_normalize_name`) **이전**에 `_validate_regex.fullmatch()` 로 검사해 틀리면 `InvalidGroupName` 을 **단일 예외**로 즉시 던진다.
5. 기존 동작(정규화, 중복 검사, include, 순환 검사)은 변경되지 않았다.