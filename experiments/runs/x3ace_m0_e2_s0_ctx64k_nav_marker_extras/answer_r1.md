### 변경 내용 요약
- `src/packaging/markers.py`: `Marker` 클래스에 `referenced_extras()` 메서드 추가. 마커 AST(`_markers`)를 재귀적으로 순회하며 `extra == "x"`, `"x" == extra`, `"x" in extras`, `"x" not in extras` 형태에서 extra 이름을 추출하고 `canonicalize_name`으로 정규화한 `frozenset`을 반환. `&`/`|`로 연결된 복합 마커도 모두 탐색.
- `src/packaging/requirements.py`: `Requirement` 클래스에 `marker_extras` 속성(property) 추가. 마커가 없으면 빈 `frozenset`, 있으면 해당 마커의 `referenced_extras()` 결과를 반환.
- 기존 동작(문자열화, 비교, 해시, 평가, pickle 등)은 전혀 변경하지 않았습니다.