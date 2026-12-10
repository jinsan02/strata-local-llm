수정을 완료했습니다. 주요 변경 내용은 다음과 같습니다:

- `src/packaging/dependency_groups.py` 파일에 `InvalidGroupName` 예외 클래스를 추가하고 `__all__` 에 등록했습니다.
- `packaging.utils._validate_regex`를 임포트하여 그룹 이름 검증에 재사용했습니다.
- `DependencyGroupResolver.__init__` 에서 `_normalize_group_names` 호출 시 정규식을 전달하고, 해당 함수 내에서 그룹 이름 검증 로직을 추가하여 `InvalidGroupName` 오류를 기존 오류(중복 이름 등)와 함께 `_ErrorCollector`로 한꺼번에 수집하도록 수정했습니다.
- `lookup()` 과 `resolve()` 메서드의 시작 부분에 정규식 검증을 추가하여, 이름이 유효하지 않으면 정규화나 기타 처리 전에 `InvalidGroupName` 단일 예외를 즉시 던지도록 했습니다.
- 기존 정규화, 중복 검사, include 및 순환 검사 동작은 변경되지 않도록 유지했습니다.