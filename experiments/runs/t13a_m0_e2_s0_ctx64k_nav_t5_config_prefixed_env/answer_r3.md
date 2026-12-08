새 테스트 파일 `tests/test_t5_config_prefixed_env.py`를 만들었습니다. 25개 테스트 함수가 `Config.from_prefixed_env`의 현재 동작을 모두 커버합니다:

- **접두사와 `_` 구분**: `FLASK_` 접두사 매칭, 커스텀 접두사, 접두사 없이 언더스코어 필요
- **값 해석**: JSON 숫자(int/float), 불(true/false), 목록, 객체, null→None, 문자열, 빈 문자열
- **해석 실패 시 문자열 유지**: 유효하지 않은 JSON 값은 원본 문자열로 유지
- **사용자 `loads` 함수**: 커스텀 loads 함수 적용, 예외 시 문자열 유지
- **`__` 중첩 키**: 다중 중첩(dict 생성), 기존 dict 유지, 중간에 비 dict 값이 있으면 TypeError
- **키 처리 순서**: `sorted` 순서 처리, 순서가 충돌할 때의 동작

모든 25개 테스트가 현재 코드에서 통과하며, 기존 `test_config.py` 테스트도 손상되지 않았습니다.