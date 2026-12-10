`src/packaging/version.py`의 `Version` 클래스에 `bump(part: str) -> Version` 메서드를 추가했습니다.

- `part`가 `"major"`, `"minor"`, `"micro"`일 때 해당 release 인덱스를 1 증가시키고, 뒤쪽 인덱스는 모두 `0`으로 설정합니다.
- 목표 인덱스가 현재 `release` 길이보다 크면 `0`을 추가로 채워 길이를 유지하거나 확장합니다.
- `pre`, `post`, `dev`, `local` 세그먼트는 모두 제거하고 `epoch`는 그대로 유지합니다.
- 유효하지 않은 `part` 값이 들어오면 `ValueError`를 발생시킵니다.
- 기존 객체는 불변이며, 새 `Version` 인스턴스를 반환합니다.