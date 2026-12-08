기존 테스트 일부가 실패한다. 원인을 찾아 소스 코드를 고쳐라.

실패한 테스트: `tests/test_pylock.py::test_is_direct`

```
================================== FAILURES ===================================
_______________________________ test_is_direct ________________________________
tests\test_pylock.py:817: in test_is_direct
    assert direct_package.is_direct
E   AssertionError: assert None
E    +  where None = Package(name='example', version=None, marker=None, requires_python=None, dependencies=None, vcs=None, directory=Packag...le=None, subdirectory=None), archive=None, index=None, sdist=None, wheels=None, attestation_identities=None, tool=None).is_direct
```

- 원인이 있는 곳을 고쳐라. 증상이 보이는 곳에 예외 처리를 덧붙이는 식으로 덮지 마라.
- 테스트 파일은 고치지 마라.
