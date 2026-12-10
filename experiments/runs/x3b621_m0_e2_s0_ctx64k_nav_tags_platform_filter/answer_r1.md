`src/packaging/utils.py` 파일에서 다음과 같이 수정했습니다:

1. `collections.abc.Iterable` import 추가
2. `parse_wheel_filename` 함수 시그니처에 `platforms: Iterable[str] | None = None` 키워드 전용 인자 추가
3. `platforms`가 `None`이 아닌 경우:
   - `str`을 직접 주면 `TypeError` 던짐
   - 각 플랫폼 이름을 `.`, `-`, 공백을 `_`로 바꾸고 소문자로 정규화
   - 태그 중 하나라도 플랫폼이 `any`이거나 정규화된 플랫폼 이름 중 하나와 일치하면 통과
   - 일치하는 태그가 없으면 `InvalidWheelFilename` 던짐
4. 기존 동작(플랫폼 검증 없이 반환)은 `platforms=None`일 때 그대로 유지