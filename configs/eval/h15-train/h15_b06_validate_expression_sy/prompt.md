기존 테스트 일부가 실패한다. 원인을 찾아 소스 코드를 고쳐라.

실패한 테스트: `tests/test_licenses.py::test_license_parentheses_exceed_nesting_limit[MIT-201]`, `tests/test_licenses.py::test_license_parentheses_exceed_nesting_limit[MIT`

```
================================== FAILURES ===================================
___________ test_license_parentheses_exceed_nesting_limit[MIT-201] ____________
tests\test_licenses.py:35: in test_license_parentheses_exceed_nesting_limit
    with pytest.raises(InvalidLicenseExpression) as exc_info:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE InvalidLicenseExpression
____ test_license_parentheses_exceed_nesting_limit[MIT AND Apache-2.0-201] ____
tests\test_licenses.py:35: in test_license_parentheses_exceed_nesting_limit
    with pytest.raises(InvalidLicenseExpression) as exc_info:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE InvalidLicenseExpression
```

- 원인이 있는 곳을 고쳐라. 증상이 보이는 곳에 예외 처리를 덧붙이는 식으로 덮지 마라.
- 테스트 파일은 고치지 마라.
