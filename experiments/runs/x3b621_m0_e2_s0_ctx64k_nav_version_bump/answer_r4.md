수정을 완료했다. `src/packaging/version.py` 파일의 `Version` 클래스에 `bump(part: str) -> Version` 메서드를 추가했다.

**수정 내용 요약:**
- `Version` 클래스에 `bump` 메서드 추가 (약 50줄)
- `part` 파라미터로 `"major"`, `"minor"`, `"micro"` 중 하나를 받음
- 해당 인덱스의 release 숫자를 1 증가시키고, 뒤의 숫자들은 모두 0으로 설정
- release 길이가 부족하면 0을 채워 확장 (예: `1` → micro → `1.0.1`)
- epoch는 유지, pre/post/dev/local은 모두 버림
- 유효하지 않은 `part` 값은 `ValueError` 발생
- 기존 객체는 변경되지 않고 새 `Version` 인스턴스 반환