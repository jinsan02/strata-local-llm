수정을 마쳤습니다. 변경 사항을 요약하면:

### 변경 내용

**`src/packaging/utils.py`**

1. **`Iterable` import 추가** (9번째 줄): `from collections.abc import Iterable`

2. **`parse_wheel_filename` 함수 시그니처 변경**:
   - 키워드 전용 인자 `platforms: Iterable[str] | None = None` 추가

3. **`platforms` 검증 로직 추가** (324~340번째 줄):
   - `platforms`가 `str`이면 `TypeError` 발생
   - 각 플랫폼 이름을 `.`, `-`, 공백 → `_`로 바꾸고 소문자로 정규화
   - 태그 중 `"any"` 플랫폼이 있으면 항상 통과
   - `"any"`가 없고 정규화된 태그 플랫폼과 입력 플랫폼의 교집합이 비어 있으면 `InvalidWheelFilename` 발생

4. **문서 업데이트**: docstring에 `platforms` 파라미터 설명, `TypeError` 예외 문서, `.. versionadded:: 26.4` 주석 추가