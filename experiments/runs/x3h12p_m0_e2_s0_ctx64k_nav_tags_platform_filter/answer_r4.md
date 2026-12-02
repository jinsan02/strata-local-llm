수정을 완료했습니다. 변경 사항을 요약하면:

1. **import 수정**: `Iterable`을 `typing`에서 추가 import하고, `_normalize_string`을 `tags` 모듈에서 import했습니다.

2. **함수 시그니처**: `platforms: Iterable[str] | None = None` 키워드 전용 인자를 추가했습니다.

3. **문서**: docstring에 `platforms` 파라미터 설명과 `:raises TypeError`, `.. versionadded:: 26.4`를 추가했습니다.

4. **플랫폼 검증 로직** (함수 끝부분에 추가):
   - `platforms`가 `str`이면 `TypeError` 던짐
   - `platforms`가 `None`이 아니면 각 플랫폼 이름을 `_normalize_string(p).lower()`로 정규화한 집합을 만듦
   - 태그 중 하나라도 `platform == "any"`이거나 정규화된 플랫폼 이름과 일치하면 통과
   - 일치하는 태그가 없으면 `InvalidWheelFilename` 던짐