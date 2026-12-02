`src/packaging/version.py`의 `Version` 클래스에 `bump(part: str) -> Version` 메서드를 추가했다.

- `part` 가 `"major"`, `"minor"`, `"micro"` 중 하나가 아니면 `ValueError` 를 던진다.
- 해당 인덱스의 release 숫자를 1 올리고, 뒤의 숫자는 모두 0 으로 만든다.
- release 길이가 부족하면 0 을 채워 늘린다.
- `__replace__` 를 사용해 epoch 는 유지하고 pre/post/dev/local 은 버린 새 `Version` 을 반환한다.