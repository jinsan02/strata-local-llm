수정을 완료했습니다. `src/packaging/version.py`의 `Version` 클래스에 `bump(part: str) -> Version` 메서드를 추가했습니다.

**변경 내용 요약:**

- `Version` 클래스의 `micro` 속성(1110행) 뒤, `_trim_release` 메서드 앞에 `bump` 메서드 추가 (1112~1161행)
- `part` 값이 `"major"` → release[0] 증가, `"minor"` → release[1] 증가, `"micro"` → release[2] 증가
- 증가할 자리가 없으면 0을 채워 해당 길이까지 확장 (예: `"1"` → micro → `"1.0.1"`)
- 증가 후 뒤쪽 모든 release 요소는 0으로 설정
- epoch는 유지, pre/post/dev/local은 모두 버림
- 유효하지 않은 `part` 값(대소문자 포함)은 `ValueError` 발생
- `self.__replace__()`를 사용해 새 `Version` 객체 반환 (원본 불변)