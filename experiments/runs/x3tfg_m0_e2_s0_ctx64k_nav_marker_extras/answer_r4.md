`src/packaging/markers.py`:
- `_extract_referenced_extras` 함수 추가: 마커 트리를 재귀적으로 순회하며 `extra` 변수 비교 및 `extras` 집합 멤버십 연산에서 참조된 extra 이름을 추출합니다.
- `Marker.referenced_extras()` 메서드 추가: 위 함수를 호출하여 정규화된 extra 이름들의 `frozenset`을 반환합니다.

`src/packaging/requirements.py`:
- `Requirement.marker_extras` 속성(property) 추가: 마커가 없으면 빈 `frozenset`, 있으면 `marker.referenced_extras()`의 결과를 반환합니다.