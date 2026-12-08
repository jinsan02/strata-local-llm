새 테스트 파일 `tests/test_t2_parse_sdist_filename.py`를 만들었습니다. 기존 테스트 파일이나 소스 코드는 수정하지 않았습니다.

**만든 테스트 파일 내용 요약:**

- `TestParseSdistFilenameBasic`: `.tar.gz` / `.zip` 기본 파싱
- `TestParseSdistFilenameExtensions`: `.tar.bz2`, 확장자 없음, 대문자 확장자 → `InvalidSdistFilename`
- `TestParseSdistFilenameHyphenInName`: 이름에 하이픈이 여러 개 있을 때 마지막 하이픈 기준으로 name/version 분리
- `TestParseSdistFilenameNameNormalization`: `canonicalize_name` 적용 (대소문자, `_`, `.` → `-`)
- `TestParseSdistFilenameVersionParsing`: epoch(`1!1.0`), local(`1.0+local`), 복합 버전 파싱
- `TestParseSdistFilenameNoHyphen`: 하이픈이 없으면 `InvalidSdistFilename`
- `TestParseSdistFilenameEmptyName`: `-1.0.tar.gz` → 빈 프로젝트 이름으로 `InvalidSdistFilename`
- `TestParseSdistFilenameInvalidVersion`: 유효하지 않은 버전 → `InvalidSdistFilename` (원인 `InvalidVersion`)
- `TestParseSdistFilenameEdgeCases`: local에 하이픈 포함(`1.0+local-1`), 빈 버전(`foo-`) 예외