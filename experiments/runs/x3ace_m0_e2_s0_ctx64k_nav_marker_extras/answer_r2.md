다음 파일들을 수정했습니다:

- `src/packaging/markers.py`: `NormalizedName` import 추가, `_extract_referenced_extras()` 재귀 헬퍼 함수 추가, `Marker.referenced_extras()` 메서드 추가.
- `src/packaging/requirements.py`: `NormalizedName` import 추가, `Requirement.marker_extras` 속성(property) 추가.

기존 동작(문자열화, 비교, 해시, 평가)은 완전히 유지되었으며, `and`/`or` 중첩 및 괄호 처리도 재귀 순회를 통해 올바르게 동작합니다.