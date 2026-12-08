새 파일 `tests/test_t2_parse_sdist_filename.py` 를 하나 만들었습니다. 내용은 다음과 같습니다:

- **`.tar.gz` / `.zip` 확장자** 기본 파싱 테스트
- **이름에 하이픈이 든 경우** (`my-package-1.0.tar.gz`) – `rpartition` 이 마지막 대시에서 분리하므로 이름과 버전이 올바르게 분리됨을 확인
- **이름 정규화** (`My_Package.1-1.0.tar.gz` → `my-package-1`)
- **버전 파싱**: 로컬 버전(`1.0+local`), 에포크(`1!1.0`), 프리릴리스(`1.0a1`), dev(`1.0.dev1`), post(`1.0.post1`)
- **잘못된 확장자** (`.tar.bz2`, `.tgz`, 확장자 없음) → `InvalidSdistFilename`
- **하이픈 없음** (`foo.tar.gz`) → `InvalidSdistFilename` (메시지에 "empty project name" 없음)
- **빈 이름** (`-1.0.tar.gz`) → `InvalidSdistFilename` (메시지에 "empty project name" 포함)
- **잘못된 버전** (`foo-bar.tar.gz`, `foo-1.0-beta.tar.gz`) → `InvalidSdistFilename`