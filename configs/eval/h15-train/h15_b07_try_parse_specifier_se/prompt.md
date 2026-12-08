기존 테스트 일부가 실패한다. 원인을 찾아 소스 코드를 고쳐라.

실패한 테스트: `tests/test_requirements.py::test_requirement_specifier_empty_items[,>=1.0]`, `tests/test_requirements.py::test_requirement_specifier_empty_items[>=1.0,,<2]`, `tests/test_requirements.py::test_requirement_specifier_empty_items[>=1.0,`, `tests/test_requirements.py::test_requirement_specifier_empty_items[>=1.0,,]`

```
================================== FAILURES ===================================
_______________ test_requirement_specifier_empty_items[,>=1.0] ________________
tests\test_requirements.py:123: in test_requirement_specifier_empty_items
    with pytest.raises(InvalidRequirement, match="Expected"):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE InvalidRequirement
______________ test_requirement_specifier_empty_items[>=1.0,,<2] ______________
tests\test_requirements.py:123: in test_requirement_specifier_empty_items
    with pytest.raises(InvalidRequirement, match="Expected"):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE InvalidRequirement
_____________ test_requirement_specifier_empty_items[>=1.0, ,<2] ______________
tests\test_requirements.py:123: in test_requirement_specifier_empty_items
    with pytest.raises(InvalidRequirement, match="Expected"):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE InvalidRequirement
_______________ test_requirement_specifier_empty_items[>=1.0,,] _______________
tests\test_requirements.py:123: in test_requirement_specifier_empty_items
    with pytest.raises(InvalidRequirement, match="Expected"):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE InvalidRequirement
```

- 원인이 있는 곳을 고쳐라. 증상이 보이는 곳에 예외 처리를 덧붙이는 식으로 덮지 마라.
- 테스트 파일은 고치지 마라.
