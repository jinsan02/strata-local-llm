모든 테스트(새 55개 + 기존 25개)가 통과했다.

### 수정 내용 요약

새 파일 `tests/test_h15_t01_canonicalize_license_e.py`를 만들고 55개 테스트 함수를 추가했다. 테스트 클래스는 다음과 같다:

1. **TestSimpleExpressions** — 단일 라이선스 식 (소문자/대문자/혼합, + 접미사)
2. **TestCompoundExpressions** — AND/OR 조합, 괄호, 중첩 괄호, 연산자 대문자 고정
3. **TestWithExceptions** — WITH 예외 표현식 (소문자/대문자/혼합)
4. **TestLicenseRef** — LicenseRef- 식 (첫 케이스 보존, ASCII 제한, invalid 문자, + 접미사 거부)
5. **TestEmptyInputs** — 빈 문자열/공백-only 입력
6. **TestSyntaxErrors** — 괄호 불일치, 연산자 순서 오류, 미지 라이선스/예외
7. **TestWithSyntaxErrors** — WITH 관련 문법 오류 (예외/라이선스 누락, 연산자 뒤 따름)
8. **TestParenthesesEdgeCases** — 괄호 단독, 앞/뒤, 중첩
9. **TestMultipleLicenseRefs** — 여러 LicenseRef 조합