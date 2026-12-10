수정 완료. 변경 내용은 다음과 같습니다.

- `src/packaging/markers.py`: `Marker.referenced_extras()` 메서드를 `Marker` 클래스에 추가했습니다. 내부에서 `_extract_referenced_extras()` 및 `_collect_extras()` 헬퍼 함수를 사용하여 마커 트리를 재귀적으로 순회하며 `extra == "x"`, `"x" == extra`, `"x" in extras` 등 모든 extra 비교 연산에 등장하는 값을 정규화하여 `frozenset[NormalizedName]`로 반환합니다. `and`/`or` 결합 및 괄호 중첩도 자연스럽게 처리됩니다.
- `src/packaging/requirements.py`: `Requirement` 클래스에 `marker_extras` 속성을 추가했습니다. 마커가 없으면 빈 `frozenset`을, 있으면 해당 마커의 `referenced_extras()` 결과를 그대로 반환합니다.
- 두 파일 모두 `NormalizedName` 타입을 `.utils`에서 임포트하여 타입 정의를 맞췄습니다.
- 기존 `__str__`, `__eq__`, `__hash__`, `evaluate` 등 모든 기존 동작과 직렬화/역직렬화 로직은 변경하지 않았습니다.