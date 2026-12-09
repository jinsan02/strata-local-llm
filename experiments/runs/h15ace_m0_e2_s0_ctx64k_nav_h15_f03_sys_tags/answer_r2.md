수정을 완료했습니다. 변경 사항을 요약하면:

**`src/packaging/tags.py`의 `sys_tags` 함수 구현:**
- 기존 `raise NotImplementedError`를 실제 구현으로 교체
- `interpreter_name()`으로 현재 인터프리터 이름 확인
- CPython(`"cp"`)인 경우 `cpython_tags(warn=warn)` 호출
- 그 외 인터프리터(PyPy 등)인 경우 `generic_tags(warn=warn)` 호출
- 기존 문서 문자열 유지 (versionchanged 주석 포함)