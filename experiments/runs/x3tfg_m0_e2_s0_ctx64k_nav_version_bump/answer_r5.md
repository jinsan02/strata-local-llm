`src/packaging/version.py`의 `Version` 클래스에 `bump(part: str) -> Version` 메서드를 추가했습니다.

구현 요약:
- `major`(0), `minor`(1), `micro`(2) 인덱스에 따라 해당 release 숫자를 1 증가시키고, 뒤따르는 숫자는 모두 0으로 초기화합니다.
- 요청한 인덱스가 현재 release 길이보다 길 경우 0을 채워 길이를 확장합니다.
- `epoch`는 그대로 유지하고, `pre`, `post`, `dev`, `local` 세그먼트는 모두 제거합니다.
- 유효하지 않은 `part` 값(대소문자 포함)이 입력되면 `ValueError`를 던집니다.
- 불변성을 위해 `__new__`로 새 인스턴스를 생성하여 반환하며, 기존 객체는 변경되지 않습니다.
- Docstring에 PEP 440 호환 예제와 함께 명세를 기술했습니다.