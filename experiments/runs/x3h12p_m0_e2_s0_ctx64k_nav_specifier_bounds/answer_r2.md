`src/packaging/specifiers.py` 파일의 `SpecifierSet` 클래스에 `bounds()` 메서드를 추가했습니다. 

해당 메서드는 각 specifier의 연산자 규칙에 따라 하한(lower)과 상한(upper)을 계산하고, 여러 specifier가 존재할 경우 가장 큰 하한과 가장 작은 상한을 선택해 `(lower, upper)` 튜플로 반환합니다. `===` 연산자가 포함되면 `ValueError` 를 던지며, 빈 집합이면 `(None, None)` 을 반환합니다. 보조로 `_max_bound`, `_min_bound`, `_wildcard_upper`, `_compatible_upper` 정적 메서드를 클래스 내부에 추가했습니다. 기존 테스트 파일은 수정하지 않았습니다.