수정을 마쳤다. `src/packaging/version.py`의 `Version` 클래스에 `bump(part: str) -> Version` 메서드를 추가했다.

**변경 내용:**
- `micro` property 뒤 (약 1111줄) 에 `bump` 메서드 추가
- `part` 가 `"major"`, `"minor"`, `"micro"` 중 하나인지 확인하고 아니면 `ValueError` 발생
- 해당 release 인덱스를 1 증가시키고, 뒤의 모든 인덱스를 0 으로 설정
- release 가 부족하면 0 을 채워 확장
- `__replace__` 로 새 `Version` 반환 (epoch 유지, pre/post/dev/local 버림)
- docstring 에 doctest 예제 포함