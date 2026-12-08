새 파일 `tests/test_t2_parse_sdist_filename.py`를 만들었습니다. 23개 테스트 함수로 다음을 커버합니다:

- **`.tar.gz` / `.zip` 확장자** — 기본 케이스와 이름에 하이픈이 있는 경우
- **이름에 하이픈 여러 개** — `rpartition("-")`로 마지막 대시에서 분리되는 동작 확인
- **이름 정규화** — `canonicalize_name` 적용 (대소문자, 언더스코어→하이픈, 중복 하이픈)
- **버전 파싱** — 로컬 버전(`+local`), dev, epoch(`1!`), post
- **잘못된 확장자** — `InvalidSdistFilename` (extension message 포함)
- **하이픈 없음 / 빈 이름** — `InvalidSdistFilename` (empty project name)
- **잘못된 버전** — 빈 버전, PEP 440 아님 → `InvalidSdistFilename`

기존 테스트 72개와 합쳐 총 95개 모두 통과합니다.