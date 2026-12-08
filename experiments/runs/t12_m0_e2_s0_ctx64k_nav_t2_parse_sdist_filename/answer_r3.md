테스트 파일 `tests/test_t2_parse_sdist_filename.py`를 새 파일로 만들었습니다. 기존 테스트 파일은 건드리지 않았습니다.

**만든 테스트 파일의 내용 요약:**

- **TestTarGzValid**: `.tar.gz` 확장자의 정상 케이스 — 단순 버전, 로컬 버전(`+local`), epoch(`1!1.0`), dev/post, 이름 정규화(대소문자, 언더스코어, 점, 여러 하이픈/점), 하이픈이 포함된 이름 등
- **TestZipValid**: `.zip` 확장자의 정상 케이스
- **TestInvalidExtension**: `.tar.gz`/`.zip` 외의 확장자(`.tar.bz2`, `.gz`, `.txt` 등)에서 `InvalidSdistFilename` 발생
- **TestNoHyphen**: 하이픈이 전혀 없는 이름에서 `InvalidSdistFilename` 발생
- **TestEmptyName**: 빈 프로젝트 이름(`-1.0.tar.gz`)에서 `InvalidSdistFilename` 발생
- **TestInvalidVersion**: 유효하지 않은 버전(`1.x`, `..`, 빈 버전, 대시 포함 버전)에서 `InvalidSdistFilename` 발생

`foo--1.0.tar.gz`는 `rpartition("-")`로 `"foo-"` / `"1.0"`로 분할되어 실제로는 유효하게 파싱되므로 테스트 케이스에서 제거했습니다.