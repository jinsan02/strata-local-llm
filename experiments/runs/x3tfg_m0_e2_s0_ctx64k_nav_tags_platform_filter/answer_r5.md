수정을 완료했습니다. `src/packaging/utils.py` 파일에 다음 사항을 구현했습니다:

1. `collections.abc.Iterable` 임포트 및 `_normalize_platform` 정규화 헬퍼 함수 추가
2. `parse_wheel_filename` 시그니처에 `platforms: Iterable[str] | None = None` 키워드 전용 인자 추가
3. `platforms`에 `str`을 직접 전달하면 `TypeError` 발생
4. 기존 파일명 검사 완료 후, 제공된 플랫폼 목록과 태그의 플랫폼을 정규화(`.` `-` ` ` → `_`, 소문자)하여 비교. `any` 플랫폼은 항상 통과, 불일치 시 `InvalidWheelFilename` 발생
5. docstring 및 버전 정보 업데이트

기존 동작은 완전히 유지되며, 기존 테스트 파일은 수정하지 않았습니다.