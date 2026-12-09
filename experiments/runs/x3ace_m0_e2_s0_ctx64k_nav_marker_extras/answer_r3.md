`packaging.markers.Marker` 클래스에 `referenced_extras()` 메서드와 내부 순회용 `_collect_extras()` 도우미 메서드를 추가했습니다. 마커 트리를 재귀적으로 탐색하여 `extra` 변수 비교(`==`, `!=`) 및 `extras`/`dependency_groups` 집합 멤버십(`in`, `not in`) 연산에 등장하는 모든 extra 이름을 정규화하여 `frozenset`으로 반환합니다.

`packaging.requirements.Requirement` 클래스에 `marker_extras` 속성(property)을 추가했습니다. 마커가 없으면 빈 `frozenset`을, 있으면 해당 마커의 `referenced_extras()` 결과를 반환합니다.

또한 `packaging.markers` 모듈의 `TYPE_CHECKING` 블록에 `NormalizedName` 타입을 import하여 타입 힌트를 정확히 맞추었습니다. 기존 동작(문자열화, 비교, 해시, 평가)에는 영향을 주지 않습니다.