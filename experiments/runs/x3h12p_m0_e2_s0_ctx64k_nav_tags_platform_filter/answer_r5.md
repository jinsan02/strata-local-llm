수정 완료. 변경 내용 요약:

1. **import 추가**: `typing.Iterable` 와 `packaging.tags._normalize_string` 을 import 함.
2. **함수 시그니처 변경**: `parse_wheel_filename` 에 `platforms: Iterable[str] | None = None` 키워드 전용 인자 추가.
3. **Docstring 업데이트**: `platforms` 파라미터 설명과 `:raises TypeError:`, `.. versionadded:: 26.5` 장 추가.
4. **검증 로직 추가** (return 직전):
   - `platforms` 가 `str` 이면 `TypeError` 던짐.
   - 주어진 플랫폼 이름들을 `_normalize_string`(`.`·`-`·공백 → `_`, 소문자) 으로 정규화해 집합으로 저장.
   - 태그 중 하나라도 `platform == "any"`이거나 정규화된 이름이 집합에 있으면 통과.
   - 모두 일치하지 않으면 `InvalidWheelFilename` 던짐.