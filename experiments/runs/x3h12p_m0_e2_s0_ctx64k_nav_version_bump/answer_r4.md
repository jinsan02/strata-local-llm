`src/packaging/version.py` 의 `Version` 클래스에 `bump(part: str) -> Version` 메서드를 추가했다.

- `part` 가 `"major"`, `"minor"`, `"micro"`인 경우 각각 release 의 첫 번째, 두 번째, 세 번째 숫자를 1 올리고 그 뒤의 숫자를 모두 0 으로 만든다.
- 올릴 자리가 release 튜플에 없으면 0 을 채워 해당 길이까지 확장한다.
- epoch 는 그대로 유지하고, pre/post/dev/local 은 모두 버린다.
- 그 외의 `part` 값은 `ValueError` 를 던진다.
- 원래 객체는 변경되지 않고 새 `Version` 인스턴스를 반환한다.