`src/packaging/utils.py`의 `parse_wheel_filename` 함수를 수정했습니다.

주요 변경 사항:
1. `from collections.abc import Iterable` import 추가
2. 함수 시그니처에 `platforms: Iterable[str] | None = None` 키워드 전용 파라미터 추가
3. 기존 파일명 검사(확장자, 이름, 버전, 빌드 번호, 태그)를 먼저 수행한 후, `platforms`가 `None`이 아닌 경우에만 플랫폼 검증 수행
4. `platforms`가 `str`인 경우 `TypeError` 발생
5. 플랫폼 이름 정규화: `.`, `-`, 공백을 `_`로 치환하고 소문자로 변환 (`packaging.tags._normalize_string`과 동일한 규칙)
6. 태그의 플랫폼 중 하나라도 `"any"`이거나 정규화된 `platforms` 목록에 포함되면 통과, 아니면 `InvalidWheelFilename` 발생
7. docstring에 `platforms` 파라미터 설명 및 버전 정보 추가
8. 기존 동작(기본값 `None`)은 변경되지 않음