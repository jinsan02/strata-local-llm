수정을 마쳤다. 변경 사항을 요약하면:

1. **`typing.Iterable` 추가**: `utils.py`의 `from typing import`에 `Iterable` 추가
2. **`_normalize_string` import**: `packaging.tags`에서 `_normalize_string` 함수를 임포트 (플랫폼 이름 정규화에 사용)
3. **`platforms` 파라미터 추가**: `parse_wheel_filename`에 키워드 전용 인자 `platforms: Iterable[str] | None = None` 추가
4. **플랫폼 검증 로직**: `platforms`가 `None`이 아니면:
   - `str`을 직접 받으면 `TypeError` 던짐
   - 모든 플랫폼 이름을 `_normalize_string(p).lower()`로 정규화
   - 태그의 플랫폼 이름도 동일하게 정규화하여 비교
   - `any` 플랫폼 태그가 있으면 무조건 통과, 아니면 정규화된 플랫폼 집합과의 교집합이 있어야 통과
   - 통과 실패 시 `InvalidWheelFilename` 던짐
5. **docstring 업데이트**: `platforms` 파라미터 설명과 `.. versionchanged:: 26.5` 추가