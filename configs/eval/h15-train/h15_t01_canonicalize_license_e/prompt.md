`packaging.licenses.canonicalize_license_expression` 의 지금 동작을 고정하는 테스트를 새 파일 `tests/test_h15_t01_canonicalize_license_e.py` 에 써라.

- pytest 테스트 함수로 쓰고, **지금 코드에서 모두 통과**해야 한다. 나중에 누가 이 코드를 잘못 고치면 실패해서 알려 주는 것이 목적이다.
- 대상의 문서와 구현(부르는 코드까지)을 읽고 다음을 다뤄라: 문서에 적힌 동작, 정상 입력과 경계 입력, 잘못된 입력일 때의 결과나 예외.
- 소스 파일과 기존 테스트 파일은 고치지 마라. 새 테스트 파일 하나만 만든다.
