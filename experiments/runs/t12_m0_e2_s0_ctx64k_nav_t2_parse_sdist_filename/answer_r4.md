새 테스트 파일 `tests/test_t2_parse_sdist_filename.py` 를 만들었습니다. 현재 코드에서 모두 통과하는 20개 테스트 케이스를 포함하며, 다음 영역을 커버합니다:

| 영역 | 테스트 |
|------|--------|
| `.tar.gz` 확장자 | 기본, epoch 포함 |
| `.zip` 확장자 | 기본, epoch 포함 |
| 잘못된 확장자 | `.tar.bz2`, 확장자 없음, `.gz` |
| 이름에 하이픈 | `my-package`, `a-b-c-d` (마지막 하이픈 기준 분리) |
| 이름 정규화 | 대문자, 점, 언더스코어, 혼합 구분자, 이중 하이픈 |
| 로컬 버전 포함 | `1.0+local` (.tar.gz, .zip) |
| 하이픈 없음 | `foo1.0.tar.gz` → `InvalidSdistFilename` |
| 빈 이름 | `-1.0.tar.gz` → `InvalidSdistFilename` |
| 잘못된 버전 | `abc`, 빈 문자열, `1..0` → `InvalidSdistFilename` |