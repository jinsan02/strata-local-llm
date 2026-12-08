테스트 파일 `tests/test_t6_json_tag.py`를 새로 만들었습니다.

**작성된 테스트 요약:**

| 카테고리 | 테스트 함수 수 | 내용 |
|---------|-------------|------|
| dumps 형식 | 2 | `separators=(',',':')` 컴팩트 구분자, `str` 반환 |
| 태그 키 | 1 | `" di", " t", " b", " m", " u", " d"` 키 존재 확인 |
| 기본 타입 | 9 | `None`, `int`, `str`, `bool`, `float`, `{}`, `[]`, `()` |
| dict | 4 | 일반 dict, 중첩 dict, tuple/list 값 포함 dict |
| tuple | 2 | TagTuple(`" t"`) 직렬화/역직렬화, list of tuples |
| list | 1 | PassList 재귀 태그 처리 |
| bytes | 1 | TagBytes(`" b") base64 인코딩/복호화 |
| Markup | 2 | TagMarkup(`" m")`, dict 내 중첩 |
| UUID | 1 | TagUUID(`" u") hex 직렬화 |
| datetime | 1 | TagDateTime(`" d") http_date 직렬화 |
| TagDict | 7 | 1-item dict가 태그 키와 겹칠 때 `" di"`로 변환, 키에 `__` 접미사 추가/제거, 2-item 이상은 PassDict 통과 |
| 중첩 구조 | 3 | 복합 구조 왕복, tuple of bytes, list with Markup |
| loads | 2 | unknown key dict 통과, multi-key dict 통과 |
| register | 3 | `force=False` 시 `KeyError`, `force=True` 시 덮어쓰기, `index` 삽입 위치 |

기존 파일은 수정하지 않았습니다.