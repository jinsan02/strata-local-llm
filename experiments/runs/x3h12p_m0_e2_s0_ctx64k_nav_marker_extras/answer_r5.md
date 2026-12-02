### 변경 내용 요약

**1. `src/packaging/markers.py`**
- `NormalizedName` 임포트 추가
- `Marker` 클래스에 `referenced_extras()` 메서드 추가
  - 마커 트리를 재귀적으로 탐색하여 `extra` 변수 비교(`==`, `!=`)와 `extras` 집합 멤버십(`in`, `not in`)에 사용된 모든 extra 이름을 정규화하여 `frozenset`으로 반환
- `_collect_referenced_extras()` 내부 헬퍼 메서드 추가

**2. `src/packaging/requirements.py`**
- `NormalizedName` 임포트 추가
- `Requirement` 클래스에 `marker_extras` 속성(property) 추가
  - 마커가 없으면 빈 `frozenset`, 있으면 해당 마커의 `referenced_extras()` 결과를 반환