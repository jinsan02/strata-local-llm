`packaging.markers.Marker`에 `referenced_extras()` 메서드를, `packaging.requirements.Requirement`에 `marker_extras` 속성을 추가했습니다.

1. **src/packaging/markers.py**
   - `NormalizedName` import 추가
   - `Marker.referenced_extras()` 메서드 추가: 마커 트리를 재귀적으로 순회하며 `extra` 변수 비교(`==`, `!=`)와 `extras` 집합 멤버십(`in`, `not in`)에 등장하는 extra 이름을 정규화하여 `frozenset`으로 반환합니다.
   - 내부 보조 메서드 `_collect_extras()` 추가

2. **src/packaging/requirements.py**
   - `NormalizedName` import 추가
   - `Requirement.marker_extras` 속성(property) 추가: 마커가 없으면 빈 `frozenset`, 있으면 해당 마커의 `referenced_extras()` 결과를 반환합니다.