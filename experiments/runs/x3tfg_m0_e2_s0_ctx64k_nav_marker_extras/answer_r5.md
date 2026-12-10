다음 두 파일에 수정을 적용했습니다.

### src/packaging/markers.py
- `NormalizedName` 타입을 `.utils`에서 import
- `_get_referenced_extras(markers)` 헬퍼 함수 추가: 마커 트리를 순회하며 `extra == "x"`, `"x" == extra`, `"x" in extras`, `"x" not in extras` 형태에서 extra 이름을 수집하고 정규화
- `Marker.referenced_extras()` 메서드 추가: `_get_referenced_extras` 결과를 `frozenset[NormalizedName]`로 반환

### src/packaging/requirements.py
- `Requirement.marker_extras` 속성(property) 추가: 마커가 없으면 빈 `frozenset`, 있으면 `self.marker.referenced_extras()` 결과 반환

(참고: markers.py의 import 줄에 `MarkerVar`가 불필요하게 추가되었을 수 있습니다. 필요시 `from ._parser import MarkerAtom, MarkerList, MarkerLogical, Op, Value, Variable`로 정리하세요.)