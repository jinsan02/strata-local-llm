테스트 파일을 작성했습니다. 기존 테스트 파일과 소스 코드는 수정하지 않았습니다.

**작성 내용 요약:**

`tests/test_t6_json_tag.py`에 37개 pytest 테스트 함수를 추가했습니다:

| 테스트 범위 | 내용 |
|---|---|
| **dumps 구분자** | `separators=(",", ":")`로 컴팩트 JSON 생성 확인 |
| **loads 왕복 - dict** | 일반 dict, 태그 키와 겹치는 1개짜리 dict (`{" t": ...}`, `{" m": ...}`) |
| **loads 왕복 - tuple** | `TagTuple` (`" t"` 태그) |
| **loads 왕복 - list** | `PassList` |
| **loads 왕복 - bytes** | `TagBytes` (`" b"` 태그, base64 인코딩) |
| **loads 왕복 - Markup** | `TagMarkup` (`" m"` 태그, `__html__` 기반) |
| **loads 왕복 - UUID** | `TagUUID` (`" u"` 태그, hex 기반) |
| **loads 왕복 - datetime** | `TagDateTime` (`" d"` 태그, HTTP date) |
| **중첩 구조** | dict→tuple, list→tuple, dict→bytes/UUID 등 |
| **tag/untag 메서드** | 개별 태그 생성/해제 동작 |
| **register** | 새 태그 등록, `force=True` 오버라이드, 중복 시 `KeyError`, `index` 삽입 위치 |
| **공백 컨테이너** | 빈 dict, list, tuple |
| **경계값** | 빈 bytes, UUID(0), datetime(1970), 특수 문자 포함 문자열 |