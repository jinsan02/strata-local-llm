모든 테스트가 통과합니다.

### 작성 내용 요약

`tests/test_t2_parse_sdist_filename.py` 파일을 새로 생성했습니다.

**Valid 케이스 (18개):**
- `.tar.gz` · `.zip` 확장자
- 이름에 하이픈이 여러 개 든 경우 (마지막 하이픈이 name/version 구분)
- 언더스코어(`_`), 점(`.`)이 포함된 이름 → canonicalize_name로 하이픈으로 정규화
- 대소문자 정규화
- 버전: epoch(`1!2.0`), pre-release(`1.0a1`, `1.0rc1`), dev/post(`1.0.dev1`, `1.0.post1`), 로컬 버전(`1.0+local`, `1.0+build.42`)

**Invalid 케이스 (15개):**
- 잘못된 확장자 (`.tar.bz2`, `.gz`, `.tar`, `.txt`, `.whl`, 확장자 없음)
- 하이픈 없이 이름+버전이 붙은 경우 (`foo1.0.tar.gz`, `1.0.tar.gz`)
- 빈 프로젝트 이름 (`-1.0.tar.gz`, `-1.0.zip`)
- 잘못된 버전 (`1.x`, `abc`, `..`, `-`)
- 확장자 체크 엣지 케이스 (`.tar.gzip`)