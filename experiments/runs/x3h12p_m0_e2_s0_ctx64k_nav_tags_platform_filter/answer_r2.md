수정 사항을 요약하면:

1. **`src/packaging/utils.py` import 추가**: `from collections.abc import Iterable`를 추가하여 타입 힌트에 사용
2. **`parse_wheel_filename` 시그니처 변경**: 키워드 전용 인자 `platforms: Iterable[str] | None = None` 추가
3. **docstring 업데이트**: `platforms` 파라미터 설명과 `.. versionadded:: 26.4` 지시문 추가
4. **플랫폼 검증 로직 추가**: 
   - `platforms`가 `None`이면 기존 동작 유지
   - `platforms`가 `str`이면 `TypeError` 던짐
   - 각 플랫폼 이름을 `Tag`와 동일한 규칙(`.`·`-`·공백 → `_`, 소문자)으로 정규화
   - 태그 중 하나라도 플랫폼이 `"any"`이거나 정규화된 플랫폼 목록에 포함되면 통과
   - 통과 못 하면 `InvalidWheelFilename` 던짐