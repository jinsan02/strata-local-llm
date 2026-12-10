`src/packaging/version.py`의 `Version` 클래스에 `bump(part: str) -> Version` 메서드를 추가했습니다.

- `part`가 `"major"`, `"minor"`, `"micro"`일 때 해당 release 인덱스를 1 증가시키고, 뒤쪽 인덱스는 모두 0으로 설정합니다.
- 인덱스가 현재 release 길이를 초과하면 0으로 채워 해당 길이까지 확장합니다 (예: `1` → micro → `1.0.1`).
- epoch는 그대로 유지하고, pre/post/dev/local 세그먼트는 모두 제거합니다.
- 유효하지 않은 `part` 값(대소문자 불일치 포함)이 들어오면 `ValueError`를 발생시킵니다.
- 기존 객체는 불변성을 유지하며, 계산 결과는 새 `Version` 인스턴스로 반환됩니다.

기존 테스트 및 다른 동작은 수정하지 않았습니다.