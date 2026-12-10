### EDIT: src/packaging/markers.py
<<<<<<< SEARCH
                elif (
                    isinstance(rhs, Variable)
                    and rhs.value in MARKERS_ALLOWING_SET
                    and isinstance(lhs, Value)
                ):
                    extras.add(lhs.value)
=======
                elif (
                    isinstance(rhs, Variable)
                    and rhs.value == "extras"
                    and isinstance(lhs, Value)
                ):
                    extras.add(lhs.value)
>>>>>>> REPLACE

`Marker.referenced_extras()` 메서드와 `Requirement.marker_extras` 속성을 추가했습니다. 마커 트리를 재귀적으로 탐색해 `extra == "x"`, `"x" == extra`, `"x" in extras` 형태에서 등장하는 extra 이름을 정규화하여 `frozenset`으로 반환하며, `dependency_groups` 등 다른 변수는 제외합니다. 기존 문자열화·비교·해시·평가 동작은 변경되지 않았습니다.