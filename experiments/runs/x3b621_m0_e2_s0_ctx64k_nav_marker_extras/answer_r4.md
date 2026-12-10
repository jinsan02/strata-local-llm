`src/packaging/markers.py`에 `_collect_referenced_extras` 재귀 헬퍼 함수를 추가하고 `Marker` 클래스에 `referenced_extras()` 메서드를 구현했습니다. 마커 트리를 순회하며 `extra` 또는 `extras` 변수가 쓰인 모든 비교/멤버십 연산의 값을 추출해 `canonicalize_name`으로 정규화된 이름으로 `frozenset`을 반환합니다.

`src/packaging/requirements.py`에 `Requirement` 클래스에 `marker_extras` 속성(property)을 추가했습니다. 마커가 없으면 빈 `frozenset`을, 있으면 `marker.referenced_extras()` 결과를 반환합니다.

기존 동작(문자열화, 비교, 해시, 평가, pickle 등)은 일절 수정하지 않았습니다.