`src/packaging/utils.py` 파일의 `parse_wheel_filename` 함수를 수정했습니다.

1. `collections.abc.Iterable` 임포트를 추가했습니다.
2. 함수 시그니처에 키워드 전용 인자 `platforms: Iterable[str] | None = None`를 추가했습니다.
3. docstring에 `platforms` 파라미터에 대한 설명과 버전 정보를 추가했습니다.
4. 기존 파일명 검사 로직 뒤에 `platforms` 검증 로직을 추가했습니다:
   - `platforms`가 `str`인 경우 `TypeError`를 발생시킵니다.
   - `platforms`의 각 문자열을 `.`, `-`, 공백을 `_`로 바꾸고 소문자로 정규화하여 집합으로 만듭니다.
   - 휠의 태그 중 플랫폼이 `any`이거나 정규화된 `platforms` 집합과 일치하는 것이 있으면 통과합니다.
   - 일치하는 것이 없으면 `InvalidWheelFilename`을 발생시킵니다.