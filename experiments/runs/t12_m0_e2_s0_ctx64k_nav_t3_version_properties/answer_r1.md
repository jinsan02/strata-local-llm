새 파일 `tests/test_t3_version_properties.py` 를 만들었습니다. 8개 속성(`public`, `base_version`, `local`, `is_prerelease`, `is_postrelease`, `is_devrelease`, `major`, `minor`, `micro`)에 대한 테스트를 포함하며, 각 속성은 다음 시나리오를 모두 커버합니다:

- 기본 버전 (예: `1.2.3`)
- 에포크 포함 (예: `1!1.2.3`)
- 프리릴리스 (alpha, beta, rc)
- 포스트릴리스 (`post0` 포함)
- 디브릴리스 (`dev0` 포함)
- 로컬 버전 (단일, 숫자, 다중 세그먼트)
- 모든 접미사 결합 (pre + post + dev + local)
- 릴리스 길이 1, 2, 3, 4

이 테스트들은 현재 코드에서 모두 통과하며, 향후 속성 구현이 잘못 고쳐지면 실패하여 회귀를 감지합니다. 기존 파일은 수정하지 않았습니다.