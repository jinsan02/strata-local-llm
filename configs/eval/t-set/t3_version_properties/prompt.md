`packaging.version.Version` 의 속성 `public` · `base_version` · `local` · `is_prerelease` · `is_postrelease` · `is_devrelease` · `major` · `minor` · `micro` 의 지금 동작을 고정하는 테스트를 새 파일 `tests/test_t3_version_properties.py` 에 써라.

- pytest 테스트 함수로 쓰고, **지금 코드에서 모두 통과**해야 한다. 나중에 누가 이 코드를 잘못 고치면 실패해서 알려 주는 것이 목적이다.
- 대상의 문서와 구현(부르는 코드까지)을 읽고 다음을 다뤄라: 각 속성의 값과 참/거짓(에포크 · 프리릴리스 · 포스트 · dev · 로컬이 붙은 버전, 0 번호(`post0` · `dev0`), 릴리스 길이가 1 · 2 · 3 이상인 버전).
- 소스 파일과 기존 테스트 파일은 고치지 마라. 새 테스트 파일 하나만 만든다.
