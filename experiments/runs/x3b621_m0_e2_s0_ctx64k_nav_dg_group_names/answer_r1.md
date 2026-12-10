### EDIT: src/packaging/dependency_groups.py
<<<<<<< SEARCH
def _validate_name(name: str) -> None:
    """Validate a group name using the same rules as core metadata Name field."""
    canonicalize_name(name, validate=True)
=======
def _validate_name(name: str) -> None:
    """Validate a group name using the same rules as core metadata Name field."""
    try:
        canonicalize_name(name, validate=True)
    except ValueError as exc:
        raise InvalidGroupName(f"name is invalid: {name!r}") from exc
>>>>>>> REPLACE

---
`_validate_name` 함수를 수정하여 `canonicalize_name`에서 발생하는 검증 오류를 `InvalidGroupName`으로 변환해 던지도록 했다. 
- `DependencyGroupResolver.__init__` 내 `_normalize_group_names` 호출 시 `_ErrorCollector`가 `InvalidGroupName`을 수집해 기존 오류(중복 등)와 함께 `ExceptionGroup`으로 한꺼번에 보고한다.
- `lookup()`과 `resolve()`는 정규화 전에 `_validate_name()`을 호출해 규칙을 위반하면 즉시 `InvalidGroupName` 단일 예외를 던진다.
- 기존 정규화, 중복 검사, include/순환 검사 로직은 그대로 유지된다.