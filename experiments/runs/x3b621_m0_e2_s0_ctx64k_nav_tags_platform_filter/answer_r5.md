수정 내용을 요약하면:

1. `src/packaging/utils.py`의 `parse_wheel_filename` 함수에 키워드 전용 인자 `platforms: Iterable[str] | None = None`을 추가했다.
2. `collections.abc.Iterable` import를 추가했다.
3. `platforms`가 `None`이 아닌 경우:
   - `str`을 직접 전달하면 `TypeError`를 던진다.
   - 각 플랫폼 이름을 `_normalize_string`과 동일한 규칙(`.`·`-`·공백 → `_`, 소문자)으로 정규화해 `frozenset`으로 만든다.
   - 태그 중 하나라도 `platform == "any"`이거나 정규화된 플랫폼 이름 집합에 포함되면 통과한다.
   - 모두 일치하지 않으면 `InvalidWheelFilename`을 던진다.
4. 기존 동작(`platforms=None`)은 변경되지 않는다.