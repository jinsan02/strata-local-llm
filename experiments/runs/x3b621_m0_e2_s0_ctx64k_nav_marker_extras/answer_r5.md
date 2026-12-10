### 변경 내용 요약

1. **`src/packaging/markers.py`**
   - `NormalizedName` 타입을 `.utils`에서 임포트했습니다.
   - `Marker` 클래스에 `referenced_extras()` 메서드를 추가했습니다. 마커 트리를 순회하며 `extra == "x"`, `"x" == extra`, `"x" in extras` 등에서 쓰인 extra 이름을 정규화된 이름으로 모아 `frozenset[NormalizedName]`로 반환합니다.
   - 재귀 순회를 위한 `_collect_referenced_extras()` 헬퍼 메서드를 추가했습니다.

2. **`src/packaging/requirements.py`**
   - `Requirement` 클래스에 `marker_extras` 속성(property)을 추가했습니다. 마커가 없으면 빈 `frozenset`을, 있으면 해당 마커의 `referenced_extras()` 결과를 반환합니다.