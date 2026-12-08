`tests/test_t6_json_tag.py` 파일을 새로 만들었다. 29개 테스트 함수가 현재 코드에서 모두 통과하며, 코드가 잘못 고쳐지면 실패하도록 작성했다.

테스트 내용:
- **TestDumpsFormat (9개)**: `dumps`의 구분자(`,`, `:`), dict/tuple/list/bytes/Markup/UUID/datetime의 태그 키(` t`, ` b`, ` m`, ` u`, ` d`), 중첩 구조의 정확한 문자열 포맷
- **TestLoadsRoundTrip (11개)**: dict/tuple/list/bytes/Markup/UUID/datetime/중첩/빈 구조의 왕복 직렬화, 결과의 타입 확인
- **TestTagDictOneItemDict (3개)**: 태그 키와 겹치는 1개짜리 dict의 ` di` 태그 처리
- **TestRegister (6개)**: 새 태그 등록, 중복 시 `KeyError`, `force=True`로 덮어쓰기, `index`로 삽입 위치 제어, `key=None` 태그 처리