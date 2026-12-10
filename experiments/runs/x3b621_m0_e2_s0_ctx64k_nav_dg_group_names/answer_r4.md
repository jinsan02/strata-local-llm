수정 사항을 요약하면:

1. **`src/packaging/dependency_groups.py`**:
   - `from .utils import _validate_regex` 추가 — core metadata `Name` 필드의 유효성 검사 정규식을 재사용
   - `InvalidGroupName` 예외 클래스 추가 (`ValueError` 하위 클래스)
   - `__all__` 에 `"InvalidGroupName"` 추가
   - `_normalize_group_names()` 에서 각 그룹 이름의 유효성을 `_validate_regex.fullmatch()` 로 검사하고, 잘못된 이름마다 `InvalidGroupName` 오류를 `_ErrorCollector` 에 추가 (중복 이름 등 기존 오류와 같은 방식으로 `ExceptionGroup` 으로 한꺼번 보고)
   - `lookup()` 과 `resolve()` 에서 정규식 검사 후 `InvalidGroupName` 을 단일 예외로 즉시 던짐 (정규화 전에 검사)