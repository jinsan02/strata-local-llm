`src/packaging/specifiers.py`의 `SpecifierSet` 클래스에 `bounds()` 메서드와 4개의 정적 헬퍼 메서드(`_max_bound`, `_min_bound`, `_next_release_version`, `_next_prefix_version`)를 추가했습니다.

주요 동작:
- 빈 세트는 `(None, None)` 반환.
- `===` 가 있으면 `ValueError` 발생.
- 각 연산자별 경계를 계산해 합산 (`lower`는 최대, `upper`는 최소, 버전 같으면 `inclusive=False`가 우선).
- `==V.*` 은 마지막 릴리스 숫자 1 증가, `~=V` 는 마지막 숫자 제거 후 1 증가.
- `!=` 은 경계에 기여하지 않음.