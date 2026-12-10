### 변경 내용 요약

1. **`InvalidGroupName` 예외 클래스 추가**: `ValueError` 하위 클래스로 생성하고 `__all__`에 등록.
2. **`packaging.utils._validate_regex` 사용**: 그룹 이름 유효성 검사에 기존 `Name` 필드 검증 정규식을 import하여 사용.
3. **`DependencyGroupResolver.__init__` 검증**: `_normalize_group_names` 함수 내에서 그룹 이름이 규칙을 따르지 않을 경우 `InvalidGroupName`을 에러 수집기에 추가하여 기존 오류와 함께 보고.
4. **`lookup()` 및 `resolve()` 즉시 검증**: 두 메서드 모두 정규화 처리 전에 그룹 이름 유효성을 검사하고, 규칙 위반 시 `InvalidGroupName`을 단일 예외로 즉시 던지도록 수정.