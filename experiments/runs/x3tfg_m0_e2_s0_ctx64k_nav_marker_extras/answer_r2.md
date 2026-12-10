수정 요약:

1. **`src/packaging/markers.py`**
   - `NormalizedName` 타입과 `MarkerVar` 타입 임포트 추가
   - `_extract_extras_from_markers(markers, extras)` 보조 함수 추가: 마커 트리를 재귀적으로 순회하며 `extra` 변수와 비교되는 모든 리터럴 값을 정규화하여 집합에 추가
   - `Marker.referenced_extras()` 메서드 추가: `_extract_extras_from_markers`를 호출해 정규화된 extra 이름들의 `frozenset`을 반환

2. **`src/packaging/requirements.py`**
   - `NormalizedName` 타입 임포트 추가
   - `Requirement.marker_extras` 속성(property) 추가: 마커가 없으면 빈 `frozenset`, 있으면 `self.marker.referenced_extras()` 결과 반환