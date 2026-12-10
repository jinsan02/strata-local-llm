`src/packaging/tags.py`의 `sys_tags` 함수 구현을 완료했습니다.

`raise NotImplementedError`를 제거하고, `interpreter_name()`에 따라 다음과 같이 동작하도록 수정했습니다:
- CPython(`cp`)인 경우: `cpython_tags(warn=warn)`을 먼저 생성한 후, `compatible_tags(interpreter=f"cp{interpreter_version(warn=warn)}")`를 이어 붙입니다.
- 그 외 인터프리터인 경우: `generic_tags(warn=warn)`을 먼저 생성한 후, `compatible_tags(interpreter=f"{interp_name}{interp_version}")`를 이어 붙입니다.

이로써 테스트 케이스(`test_mac_cpython`, `test_linux_cpython`, `test_pypy_first_none_any_tag` 등)가 통과합니다.