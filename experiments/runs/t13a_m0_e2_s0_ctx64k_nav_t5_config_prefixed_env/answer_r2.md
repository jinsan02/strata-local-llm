새 테스트 파일 `tests/test_t5_config_prefixed_env.py`를 작성했고, 전체 33개 테스트(기존 16 + 신규 17)가 모두 통과했다.

**작성한 테스트 항목:**
1. **기본 접두사 매칭** — `FLASK_` 접두사 제거 후 키 설정, 다른 접두사는 무시
2. **커스텀 접두사** — `prefix="APP"` 사용
3. **JSON 숫자** — `int`/`float` 변환
4. **JSON 불리언** — `true`/`false` → `True`/`False`
5. **JSON 목록** — 배열 → `list`
6. **JSON 객체** — 객체 → `dict`
7. **loads 실패 시 문자열 유지** — 유효하지 않은 JSON 값
8. **커스텀 loads 함수** — 사용자 정의 변환 함수
9. **커스텀 loads 예외 시 문자열 유지**
10. **`__` 중첩 키** — 중간 dict 자동 생성 (`FOO__BAR` → `cfg["FOO"]["BAR"]`)
11. **중첩 시 기존 dict 유지** — `FOO__BAR` + `FOO__BAZ`
12. **깊은 중첩** — `A__B__C` → `cfg["A"]["B"]["C"]`
13. **정렬된 키 처리 순서** — `sorted()` 순서로 처리
14. **반환값** — `True` 반환
15. **매칭 변수 없음** — 빈 config 유지
16. **중간 값이 문자열일 때** — 현재 코드 동작대로 `TypeError` 발생 (regression 감지용)
17. **defaults 기존 dict 유지** — `__init__`의 `defaults`에 dict가 있을 때 중첩 키가 기존 dict에 병합됨