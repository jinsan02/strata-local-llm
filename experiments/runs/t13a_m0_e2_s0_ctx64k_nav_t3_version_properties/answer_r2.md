새 파일 `tests/test_t3_version_properties.py`를 만들었습니다. 113개의 테스트 함수가 `public`, `base_version`, `local`, `is_prerelease`, `is_postrelease`, `is_devrelease`, `major`, `minor`, `micro` 속성을 각각 테스트합니다.

각 속성마다 다음 케이스를 다뤘습니다:
- 기본 버전 (예: `1.2.3`)
- 에포크 붙은 버전 (예: `1!2.0.0`)
- 프리릴리스 (`a`, `b`, `rc`, `0` 번호)
- 포스트릴리스 (`post0`, `post1`)
- DEV릴리스 (`dev0`, `dev1`)
- 로컬 버전 세그먼트 (`+abc`, `+ubuntu.1`)
- 릴리스 길이 1 (`0`), 2 (`1.2`), 3+ (`1.2.3.4.5`)

전체 테스트(기존 51,378 + 신규 113 = 51,491)가 모두 통과합니다.