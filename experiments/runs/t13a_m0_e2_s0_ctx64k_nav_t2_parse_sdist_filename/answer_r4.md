새 테스트 파일 `tests/test_t2_parse_sdist_filename.py`를 만들었습니다. 기존 테스트 파일은 수정하지 않았습니다.

**작성된 테스트 항목:**
- `.tar.gz` / `.zip` 기본 파싱 (버전, epoch 포함)
- 이름에 하이픈이 여러 개 있을 때 마지막 하이픈 기준으로 분리
- 이름 정규화: 대문자→소문자, 언더스코어/점→하이픈, 연속 하이픈 통합
- 로컬 버전(`1.0+local`), dev/post 버전 파싱
- 하이픈이 없는 파일명 → `InvalidSdistFilename`
- 빈 프로젝트 이름(`-1.0.tar.gz`) → `InvalidSdistFilename`
- 잘못된 버전 형식 → `InvalidSdistFilename`
- 잘못된 확장자(`.tar.bz2`, 확장자 없음, 대문자 확장자) → `InvalidSdistFilename`
- 반환된 이름이 `canonicalize_name()` 결과와 일치하는지 검증

전체 테스트 96개 모두 통과했습니다.