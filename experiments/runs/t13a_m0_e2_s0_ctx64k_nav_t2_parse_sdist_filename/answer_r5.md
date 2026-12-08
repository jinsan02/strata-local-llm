새 테스트 파일 `tests/test_t2_parse_sdist_filename.py`를 생성했다. 기존 테스트와 함께 전체 115개 테스트가 모두 통과한다.

테스트 파일에 담은 내용:
- **`.tar.gz` 정상 케이스**: `foo-1.0.tar.gz`, `my-package-0.1.tar.gz`, 로컬 버전(`1.0+local`) 등
- **`.zip` 정상 케이스**: 동일 패턴으로 `.zip` 확장자 지원 확인
- **이름 정규화**: `foo_bar`, `Foo.Bar`, `foo----bar` 등이 `canonicalize_name`으로 올바르게 정규화됨 확인
- **이름에 하이픈 여러 개**: `my-cool-package-1.0.tar.gz`에서 `rpartition`이 마지막 `-`에서 나누어 name=`my-cool-package`, version=`1.0`이 됨 확인
- **잘못된 확장자 예외**: `.tar.bz2`, `.gz`, `.whl`, `.TAR.GZ` 등이 `InvalidSdistFilename` 발생
- **하이픈 없음 예외**: `foo1.0.tar.gz` 등이 `InvalidSdistFilename` 발생
- **빈 이름 예외**: `-1.0.tar.gz`가 `InvalidSdistFilename` (메시지에 "empty project name" 포함)
- **잘못된 버전 예외**: `foo-1.x.tar.gz`, `foo-invalid.tar.gz` 등이 `InvalidSdistFilename` 발생