수정 완료. `src/packaging/version.py`의 `Version` 클래스에 `bump(part: str) -> Version` 메서드를 추가했다.

- `part`가 `"major"`, `"minor"`, `"micro"` 중 하나이면 해당 인덱스의 release 숫자를 1 올리고 뒤의 모든 숫자를 0으로 설정한다.
- 올릴 자리가 release 길이를 초과하면 0을 채워 확장한다 (예: `1` → micro → `1.0.1`).
- epoch는 유지하고, pre/post/dev/local은 모두 `None`으로 초기화한다.
- 유효하지 않은 `part` 값은 `ValueError`를 던진다.
- `__replace__`를 사용해 새 `Version` 객체를 반환하므로 원래 객체는 변경되지 않는다.