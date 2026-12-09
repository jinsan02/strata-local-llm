수정을 완료했습니다. 검증 결과:

- `src/packaging/version.py` 의 `Version` 클래스에 `bump(part: str) -> Version` 메서드를 추가했습니다.
- `part` 가 `"major"`, `"minor"`, `"micro"` 외의 값이면 `ValueError` 를 던집니다.
- 해당 위치의 release 숫자를 1 올리고, 뒤의 모든 숫자를 0 으로 만듭니다.
- release 길이가 부족한 경우 0 으로 채워 늘립니다 (예: `1` → micro → `1.0.1`).
- `__replace__` 를 사용해 epoch 는 유지하고 pre/post/dev/local 은 모두 버립니다.
- `__replace__` 는 값이 변경되지 않으면 자기 자신을, 변경되면 새 `Version` 인스턴스를 반환하므로 원래 객체는 변하지 않습니다.