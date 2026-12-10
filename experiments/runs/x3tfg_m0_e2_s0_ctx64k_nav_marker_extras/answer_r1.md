다음 두 파일에 새로운 메서드와 속성을 추가했습니다.

1. `src/packaging/markers.py`: `Marker` 클래스에 `referenced_extras()` 메서드를 추가했습니다. 마커 트리를 재귀적으로 순회하며 `extra` 변수와의 비교(`==`, `!=`)와 `extras` 집합에 대한 멤버십 확인(`in`, `not in`)에서 등장하는 extra 이름을 정규화하여 `frozenset`으로 반환합니다. 내부적으로 `_collect_referenced_extras()` 정적 메서드를 사용하여 트리를 탐색합니다.
2. `src/packaging/requirements.py`: `Requirement` 클래스에 `marker_extras` 속성(property)을 추가했습니다. 마커가 없으면 빈 `frozenset`을, 있으면 해당 마커의 `referenced_extras()` 결과를 반환합니다.