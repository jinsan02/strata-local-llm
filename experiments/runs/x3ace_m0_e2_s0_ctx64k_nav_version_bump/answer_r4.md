`src/packaging/version.py`의 `Version` 클래스에 `bump(part: str) -> Version` 메서드를 추가했습니다.

**변경 내용:**
- `bump` 메서드 추가 (line 597~650): `part`가 `"major"`, `"minor"`, `"micro"` 중 하나인지 검증하고, 해당 인덱스의 release 숫자를 1 증가시킨 뒤 뒤의 모든 숫자를 0으로 리셋합니다. release 길이가 부족하면 0을 채워 늘립니다. epoch는 유지하고 pre/post/dev/local은 모두 버립니다. 유효하지 않은 `part` 값은 `ValueError`를 던집니다.
- 기존 동작은 변경되지 않았습니다.