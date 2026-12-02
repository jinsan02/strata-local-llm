수정 완료. `src/packaging/version.py`의 `Version` 클래스에 `bump(part: str) -> Version` 메서드를 추가했다.

- `part`가 `"major"`·`"minor"`·`"micro"`일 때 각각 release의 첫째·둘째·셋째 숫자를 1 올리고 뒤를 0으로 채움
- release 길이가 부족하면 0을 채워 확장 (예: `1` → micro → `1.0.1`)
- epoch는 유지하고 pre/post/dev/local은 모두 버림
- 그 밖의 `part` 값은 `ValueError` 던짐
- 기존 객체는 불변이며 새 `Version` 객체 반환