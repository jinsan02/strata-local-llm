기존 테스트 일부가 실패한다. 원인을 찾아 소스 코드를 고쳐라.

실패한 테스트: `tests/test_specifiers.py::TestIsUnsatisfiable::test_unsatisfiable_prereleases_false[===1.0a1]`, `tests/test_specifiers.py::TestIsUnsatisfiable::test_unsatisfiable_prereleases_false[===1.0.dev0]`, `tests/test_specifiers.py::TestIsUnsatisfiable::test_satisfiable_prereleases_false[===foobar]`

```
================================== FAILURES ===================================
_____ TestIsUnsatisfiable.test_unsatisfiable_prereleases_false[===1.0a1] ______
tests\test_specifiers.py:3221: in test_unsatisfiable_prereleases_false
    assert ss.is_unsatisfiable(), f"Expected unsatisfiable: {spec_str!r}"
E   AssertionError: Expected unsatisfiable: '===1.0a1'
E   assert False
E    +  where False = is_unsatisfiable()
E    +    where is_unsatisfiable = <SpecifierSet('===1.0a1', prereleases=False)>.is_unsatisfiable
____ TestIsUnsatisfiable.test_unsatisfiable_prereleases_false[===1.0.dev0] ____
tests\test_specifiers.py:3221: in test_unsatisfiable_prereleases_false
    assert ss.is_unsatisfiable(), f"Expected unsatisfiable: {spec_str!r}"
E   AssertionError: Expected unsatisfiable: '===1.0.dev0'
E   assert False
E    +  where False = is_unsatisfiable()
E    +    where is_unsatisfiable = <SpecifierSet('===1.0.dev0', prereleases=False)>.is_unsatisfiable
______ TestIsUnsatisfiable.test_satisfiable_prereleases_false[===foobar] ______
tests\test_specifiers.py:3232: in test_satisfiable_prereleases_false
    assert not ss.is_unsatisfiable(), f"Expected satisfiable: {spec_str!r}"
               ^^^^^^^^^^^^^^^^^^^^^
src\packaging\specifiers.py:1192: in is_unsatisfiable
    result = self._check_arbitrary_unsatisfiable()
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
src\packaging\specifiers.py:1225: in _check_arbitrary_unsatisfiable
    and candidate.is_prerelease
        ^^^^^^^^^^^^^^^^^^^^^^^
E   AttributeError: 'NoneType' object has no attribute 'is_prerelease'
```

- 원인이 있는 곳을 고쳐라. 증상이 보이는 곳에 예외 처리를 덧붙이는 식으로 덮지 마라.
- 테스트 파일은 고치지 마라.
