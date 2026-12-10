수정 내용 요약:

1. **`src/packaging/utils.py`** — `parse_wheel_filename` 함수에 키워드 전용 인자 `platforms: Iterable[str] | None = None` 추가
   - `collections.abc.Iterable` import 추가
   - `tags._normalize_string` import 추가
   - `platforms`가 `None`이 아니면:
     - `str`을 직접 주면 `TypeError` 던짐
     - 각 플랫폼 이름을 `_normalize_string(p).lower()`로 정규화하여 집합으로 저장
     - 태그 중 `platform == "any"`인 것이 있거나 정규화된 태그 플랫폼이 제공된 플랫폼 집합과 일치하면 통과
     - 일치하는 것이 없으면 `InvalidWheelFilename` 던짐
   - 기존 동작(`platforms=None`)은 그대로 유지
   - docstring에 `.. versionadded:: 26.4` 및 파라미터 설명 추가