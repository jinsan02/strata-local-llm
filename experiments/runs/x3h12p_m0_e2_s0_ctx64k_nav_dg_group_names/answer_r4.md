수정 완료. 변경 사항을 요약하면:

1. **`InvalidGroupName` 예외 클래스 추가** (47-54 줄): `ValueError` 하위 클래스로, 의존성 그룹 이름이 core metadata `Name` 규칙을 따르지 않을 때 사용.

2. **`__all__` 에 `InvalidGroupName` 추가** (25 줄): 공개 API로 노출.

3. **`_validate_regex` import** (17 줄): `packaging.utils` 에서 이미 구현된 정규식을 재사용. 새 정규식 만들지 않음.

4. **`DependencyGroupResolver.__init__` → `_normalize_group_names` 수정** (341-346 줄): 그룹 이름이 `_validate_regex.fullmatch()` 를 통과하지 못하면 `InvalidGroupName` 을 `_ErrorCollector` 에 추가하고 `continue` 로 건너뜀. 기존 중복 이름 검사 로직과 같은 방식으로 한꺼번에 보고. 메시지에는 `repr` 형태 포함.

5. **`lookup()` 수정** (159-160 줄): 정규화 전에 `_validate_regex.fullmatch()` 로 검사하고, 실패 시 `InvalidGroupName` 단일 예외를 즉시 던짐.

6. **`resolve()` 수정** (174-175 줄):同上 — 정규화 전에 검사하고 실패 시 `InvalidGroupName` 단일 예외를 즉시 던짐.