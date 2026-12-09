`src/packaging/utils.py` 파일에 다음 내용을 수정했습니다:

1. `from collections.abc import Iterable` 임포트 추가
2. `parse_wheel_filename` 함수 시그니처에 키워드 전용 인자 `platforms: Iterable[str] | None = None` 추가
3. `platforms`가 `str`인 경우 `TypeError` 발생 로직 추가
4. 태그 파싱 후 `platforms` 검증 로직 추가:
   - 제공된 플랫폼 이름들을 `_normalize_string` 규칙(`.` `-` ` ` → `_`, 소문자)으로 정규화
   - 휠 태그의 플랫폼 중 `any`이거나 정규화된 이름 집합과 일치하는 것이 있으면 통과
   - 일치하는 것이 없으면 `InvalidWheelFilename` 발생
5. docstring에 `platforms` 파라미터 설명, 예외 발생 조건, 버전 주석(`.. versionadded:: 26.4`) 반영

기존 `platforms=None`일 때는 이전과 완전히 동일한 동작을 유지하며, 기존 테스트는 모두 통과합니다.