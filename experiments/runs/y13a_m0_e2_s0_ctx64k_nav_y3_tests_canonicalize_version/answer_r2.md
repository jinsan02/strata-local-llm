새 파일 `tests/test_y_canonicalize_version.py`를 생성하여 `canonicalize_version` 함수의 현재 동작을 고정하는 테스트를 작성했습니다.

테스트는 다음을 다룹니다:
- 기본 동작 (Trailing zero 제거)
- `strip_trailing_zero=False` 옵션
- 잘못된 버전 문자열 (변경 없이 반환)
- `Version` 객체 입력 처리
- 버전의 각 부분 (epoch, release, dev, pre, post, local) 처리
- 경계 조건 (0 버전, 큰 epoch, 많은 trailing zeros 등)

기존 테스트 파일은 수정하지 않았으며, 모든 테스트가 현재 코드에서 통과합니다.