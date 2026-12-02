다음과 같이 수정했습니다.

1. `packaging.utils`에서 `InvalidName`, `canonicalize_name` 임포트 추가
2. `__all__`에 `InvalidGroupName` 추가
3. `InvalidGroupName` 예외 클래스 정의 (`ValueError` 하위)
4. `_validate_group_name()` 헬퍼 함수 추가: `canonicalize_name(..., validate=True)`로 검사 실패 시 `InvalidGroupName` 단일 예외를 즉시 던짐
5. `_normalize_group_names()` 수정: 그룹 키 유효성 검사 후 실패 시 `errors.error()`로 `InvalidGroupName`을 수집 (기존 중복 이름 오류 등と同様 `errors.finalize()`에서 일괄 보고)
6. `DependencyGroupResolver.lookup()`, `resolve()` 수정: `_normalize_name()` 대신 `_validate_group_name()` 호출하여 초기 단계에서 즉시 검사 및 예외 던짐

기존 정규화, 중복 검사, include 및 순환 검사 로직은 변경되지 않았습니다.