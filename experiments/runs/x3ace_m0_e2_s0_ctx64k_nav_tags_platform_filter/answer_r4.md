수정을 마쳤습니다. 변경 사항을 요약하면:

1. **`src/packaging/utils.py` 수정**:
   - `from collections.abc import Iterable` import 추가
   - `_normalize_platform()` 헬퍼 함수 추가: `.`, `-`, 공백을 `_`로 바꾸고 소문자로 변환 (PEP 625/tags 모듈의 `_normalize_string`과 동일한 규칙)
   - `parse_wheel_filename()` 시그니처에 `platforms: Iterable[str] | None = None` 키워드 전용 인자 추가
   - `platforms`가 `None`이 아니면:
     - `str`을 직접 전달하면 `TypeError` 발생
     - 주어진 iterable의 각 문자열을 `_normalize_platform()`로 정규화하여 `frozenset`으로 저장
     - 태그의 플랫폼 중 `"any"`이거나 정규화된 플랫폼 집합에 포함되면 통과, 아니면 `InvalidWheelFilename` 발생
   - 기존 동작(확장자, 이름, 버전, 빌드 번호, 태그 검증)은 모두 변경되지 않음
   - docstring에 `platforms` 파라미터 설명과 `TypeError` raise 명시, versionchanged 주석 추가