`src/packaging/dependency_groups.py` 파일에 다음 사항을 수정했습니다:

1. `InvalidGroupName` (`ValueError` 하위 클래스) 예외를 추가하고 `__all__`에 등록했습니다.
2. `packaging.utils._validate_regex`를 임포트하여 PEP 735 그룹 이름 검증을 기존 `Name` 필드 규칙과 동일하게 적용했습니다.
3. `_normalize_group_names()`에서 각 그룹 키를 검증하고, 규칙 위반 시 `_ErrorCollector`를 통해 기존 오류(`DuplicateGroupNames` 등)와 함께 한꺼번에 보고하도록 수정했습니다.
4. `lookup()`과 `resolve()` 메서드에서 입력된 그룹 이름을 정규화/처리하기 전에 먼저 검증하여, 규칙 위반 시 `InvalidGroupName`을 단일 예외로 즉시 던지도록 수정했습니다.
5. 기존 유효한 이름에 대한 정규화, 중복 검사, include 및 순환 검사 로직은 변경하지 않았습니다.