수정 완료. 변경 내용 요약:

1. `collections.abc.Iterable` import 추가
2. `parse_wheel_filename` 시그니처에 `platforms: Iterable[str] | None = None` 파라미터 추가
3. docstring 에 platforms 파라미터 설명과 `.. versionadded:: 26.4` 주석 추가
4. platforms 검증 로직 추가:
   - `str` 을 주면 `TypeError` 던짐
   - 각 플랫폼 이름을 `.`·`-`·공백을 `_` 로 바꾸고 소문자로 정규화
   - 태그 중 `platform == "any"`이거나 정규화된 이름이 일치하면 통과
   - 일치하는 플랫폼이 없으면 `InvalidWheelFilename` 던짐
   - `platforms=None` (기본값) 은 기존 동작과 동일하게 아무 검사도 하지 않음