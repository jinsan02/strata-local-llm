수정을 마쳤습니다. `sys_tags` 함수를 다음과 같이 구현했습니다:

1. **CPython인 경우** (`interpreter_name() == "cp"`): `cpython_tags(warn=warn)`를 호출하여 CPython 전용 태그(구현체-ABI-플랫폼, abi3, none 등)를 생성
2. **그 외 인터프리터**: `generic_tags(warn=warn)`를 호출하여 일반 태그 생성
3. **호환 태그**: `compatible_tags(interpreter=...)`를 호출하여 `py*-none-<platform>`, `<interpreter>-none-any`, `py*-none-any` 태그를 순서대로 생성

`warn` 파라미터는 `cpython_tags`/`generic_tags`로 전달되며, `compatible_tags`에는 현재 인터프리터 이름과 버전(예: "cp311", "pp310")을 `interpreter` 파라미터로 전달하여 `<interpreter>-none-any` 태그가 올바르게 생성되도록 했습니다.