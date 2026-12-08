모든 27개 새 테스트와 기존 테스트 72개를 포함한 99개 테스트가 모두 통과했습니다.

새로 만든 `tests/test_t2_parse_sdist_filename.py`에서 다룬 항목:

- **`.tar.gz` / `.zip` 확장자** — 정상 파싱 테스트
- **잘못된 확장자** (`.whl`, `.txt`) — `InvalidSdistFilename` 예외
- **이름에 하이픈이 든 경우** — `rpartition("-")`가 마지막 하이픈에서 분리하므로 `my-awesome-package-1.0` → name=`my-awesome-package`, version=`1.0`
- **이름 정규화** — 대문자 → 소문자, `_`/`.` → `-`
- **버전 파싱** — 로컬 버전(`1.0+local`), 에포크(`1!1.0`), 프리릴리스(`1.0a1`), dev(`1.0.dev1`)
- **하이픈 없음** (`foo.tar.gz`) — `InvalidSdistFilename`
- **빈 이름** (`-1.0.tar.gz`) — `InvalidSdistFilename`
- **잘못된 버전** (`abc`, `.`, `.1`, `1 .0`) — `InvalidSdistFilename`
- **여러 하이픈** — `rpartition` 동작 확인 (`foo-1-0` → name=`foo-1`, version=`0`은 유효)