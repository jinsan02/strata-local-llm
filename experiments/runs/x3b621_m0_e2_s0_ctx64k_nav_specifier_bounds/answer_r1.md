### 변경 내용 요약
1. `src/packaging/specifiers.py` 파일 내 `class SpecifierSet` 정의 앞에 `_more_restrictive_lower`, `_more_restrictive_upper` 헬퍼 함수를 추가했습니다. 두 함수는 버전이 같을 때 `inclusive=False`가 더 제한적이므로 이를 우선하도록 하는 타이어 브레이킹 로직을 담당합니다.
2. `class SpecifierSet` 내에 `bounds(self)` 메서드를 추가했습니다. 메서드는 `self._specs`를 순회하며 각 specifier의 연산자에 따라 하한(lower)과 상한(upper) 튜플을 생성하고, 헬퍼 함수를 통해 가장 제한적인 경계로 결합합니다. `===` 연산자가 포함되면 `ValueError` 를 던지며, specifier가 없는 빈 집합일 경우 `(None, None)` 을 반환합니다.
3. 기존 테스트 파일 및 `prereleases` 관련 기존 동작은 전혀 변경하지 않았습니다.