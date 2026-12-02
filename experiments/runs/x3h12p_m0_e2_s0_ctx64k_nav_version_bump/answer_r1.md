`src/packaging/version.py`의 `Version` 클래스에 `bump(part: str) -> Version` 메서드를 추가했습니다.

- `part`가 `"major"`, `"minor"`, `"micro"` 중 하나가 아니면 `ValueError`를 던집니다.
- 해당 인덱스의 release 숫자를 1 올리고, 뒤의 모든 숫자를 0으로 만듭니다.
- release 길이가 부족하면 0을 채워 늘립니다.
- pre, post, dev, local은 모두 버리고, epoch는 `__replace__`를 통해 그대로 유지합니다.
- 원래 객체는 변경되지 않습니다.