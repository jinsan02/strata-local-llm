테스트 파일 `tests/test_y_canonicalize_version.py`를 새로 만들었습니다. 기존 파일은 수정하지 않았습니다.

**테스트 내용 (11개 클래스, 59개 테스트):**
1. **TestStripTrailingZeroDefault** – 기본 trailing-zero 스트리핑 동작 (`1.0.0` → `"1"`, `1.4.0.0.0` → `"1.4"` 등)
2. **TestNoStripTrailingZero** – `strip_trailing_zero=False` 옵션
3. **TestInvalidVersionStrings** – 잘못된 버전 문자열(`"foo bar baz"`, `"lolwat"`, `"1.0.1-test7"`)은 그대로 반환
4. **TestVersionObjectInput** – `Version` 객체 입력 처리
5. **TestEpoch** – epoch 처리 (`100!0.0` → `"100!0"`)
6. **TestPreRelease** – pre-release 세그먼트 (alpha, beta, rc)
7. **TestPostRelease** – post-release 세그먼트
8. **TestDevRelease** – dev release 세그먼트
9. **TestLocalVersion** – local version 세그먼트
10. **TestCombinations** – 여러 세그먼트가 조합된 버전
11. **TestEdgeCases** – 경계 케이스 (0 버전, `"v"` 접두사, 공백, 큰 숫자 등)

모든 테스트가 현재 코드에서 통과하며, 함수나 `_trim_release()`를 잘못 고치면 실패하게 됩니다.