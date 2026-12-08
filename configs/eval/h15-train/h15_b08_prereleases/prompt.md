기존 테스트 일부가 실패한다. 원인을 찾아 소스 코드를 고쳐라.

실패한 테스트: `tests/test_specifiers.py::TestSpecifierInternal::test_arbitrary_wildcard_is_not_stripped`

```
================================== FAILURES ===================================
________ TestSpecifierInternal.test_arbitrary_wildcard_is_not_stripped ________
tests\test_specifiers.py:1247: in test_arbitrary_wildcard_is_not_stripped
    assert spec.prereleases is None
E   AssertionError: assert False is None
E    +  where False = <Specifier('===1.*')>.prereleases
```

- 원인이 있는 곳을 고쳐라. 증상이 보이는 곳에 예외 처리를 덧붙이는 식으로 덮지 마라.
- 테스트 파일은 고치지 마라.
