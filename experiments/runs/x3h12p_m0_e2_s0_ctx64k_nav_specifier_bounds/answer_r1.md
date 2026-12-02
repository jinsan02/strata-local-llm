`src/packaging/specifiers.py` 파일에 다음을 추가했습니다:

1. `_specifier_bounds(spec)` 헬퍼 함수: 단일 `Specifier`의 연산자와 버전을 파싱해 `(lower, upper)` 경계 튜플을 생성합니다. 와일카드(`.*`)와 `~=`의 upper는 epoch를 유지하고 release 숫자만으로 계산합니다.
2. `SpecifierSet.bounds()` 메서드: 모든 specifier의 경계를 순회하며 가장 큰 `lower`와 가장 작은 `upper`를 선택합니다. 버전이 동일할 때는 `inclusive=False`가 더 좁은 범위이므로 우선합니다. 빈 세트는 `(None, None)`을, `===`가 포함되면 `ValueError`를 던집니다.

기존 테스트 파일은 수정하지 않았습니다.