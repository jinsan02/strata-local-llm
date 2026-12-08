새 테스트 파일 `tests/test_t6_json_tag.py`를 생성했습니다. 테스트 내용은 다음과 같습니다:

1. **dumps 형식**: 구분자 `(,)`, `(:)` 가 공백 없이 사용됨 확인
2. **loads 왕복**: dict, tuple, list, bytes, Markup, UUID, datetime 각각 `dumps → loads` 후 원본과 동등하고 타입이 보존됨 확인
3. **1-item dict 태그**: 태그 키와 같은 키를 가진 1개 항목 dict가 TagDict로 처리되어 왕복 시 원복됨 확인
4. **태그 문자열 형식**: tuple(`{" t":...}`), bytes(`{" b":"base64"}`), Markup(`{" m":"..."}`), UUID(`{" u":"hex"}`), datetime(`{" d":"HTTP-date"}`) 의 정확한 JSON 구조 확인
5. **register**: duplicate key 시 KeyError 발생, `force=True` 로 오버라이트 가능, `index` 로 삽입 위치 지정 가능, `key=None` 태그 등록 허용
6. **기본 태그**: 6개 기본 태그(` di`, ` t`, ` b`, ` m`, ` u`, ` d`) 가 모두 등록됨 확인