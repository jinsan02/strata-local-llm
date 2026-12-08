새 파일 `tests/test_t5_config_prefixed_env.py`를 생성했습니다. 현재 `Config.from_prefixed_env` 구현이 모두 통과하도록 다음 사항을 테스트합니다:
- 접두사 및 `_` 구분, 다른 접두사 지원
- JSON 타입(숫자, 불, 목록, 객체) 파싱 및 실패 시 문자열 유지
- 사용자 정의 `loads` 함수 및 예외 발생 시 동작
- `__`를 이용한 중첩 키 생성 및 기존 dict 유지
- `sorted` 기반 키 처리 순서
- `monkeypatch`를 활용한 환경 변수 mocking

기존 소스 및 테스트 파일은 수정하지 않았습니다. 이 테스트들은 현재 코드가 변경되면 실패하여 회귀(regression)를 알려줄 것입니다.