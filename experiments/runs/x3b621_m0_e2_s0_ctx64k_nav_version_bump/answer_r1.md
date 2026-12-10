수정 내용을 요약하면:

`src/packaging/version.py`의 `Version` 클래스에 `bump(part: str) -> Version` 메서드를 추가했습니다. 메서드는 `_trim_release` 앞에 삽입되었습니다.

주요 동작:
- `part`가 `"major"`/`"minor"`/`"micro"`일 때 각각 release의 0/1/2번 인덱스를 1 올리고, 그 이후 인덱스를 모두 0으로 설정
- 올릴 자리가 release 길이보다 크면 0을 채워 해당 자리까지 늘림 (예: `1` → micro → `1.0.1`)
- `__replace__`를 사용해 epoch는 유지하고 pre/post/dev/local은 모두 None으로 버림
- invalid `part` 값은 `ValueError` 발생
- 원래 객체는 불변이며 새 `Version` 인스턴스를 반환