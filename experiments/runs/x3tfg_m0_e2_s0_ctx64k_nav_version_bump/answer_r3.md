`src/packaging/version.py`의 `Version` 클래스에 `bump(part: str) -> Version` 메서드를 추가했습니다.

- `part`가 `"major"`, `"minor"`, `"micro"` 중 하나면 해당 위치의 release 숫자를 1 올리고, 그 뒤의 모든 release 숫자를 0으로 만듭니다.
- 올릴 자리가 현재 release 길이보다 길면 0을 채워 release 길이를 확장합니다.
- epoch는 그대로 유지하고, pre/post/dev/local 세그먼트는 모두 `None`으로 초기화하여 제거합니다.
- 그 외 `part` 값(대소문자 포함)은 `ValueError`를 던집니다.
- 기존 객체는 변경되지 않으며, 새 `Version` 인스턴스를 반환합니다.
- 메서드 docstring에 동작 예시와 함께 명세를 추가했습니다.

기존 테스트 파일은 수정하지 않았습니다.