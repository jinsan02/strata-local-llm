기존 테스트 일부가 실패한다. 원인을 찾아 소스 코드를 고쳐라.

실패한 테스트: `tests/test_markers.py::TestMarker::test_marker_atom_whitespace[True-]`, `tests/test_markers.py::TestMarker::test_marker_atom_whitespace[True-`, `tests/test_markers.py::TestMarker::test_marker_atom_whitespace[True-\t]`, `tests/test_markers.py::TestMarker::test_marker_atom_whitespace[True-`, `tests/test_markers.py::TestMarker::test_parses_nesting_at_limit`, `tests/test_markers.py::TestMarker::test_str_repr_eq_hash[(python_version` 외 1개

```
================================== FAILURES ===================================
________________ TestMarker.test_marker_atom_whitespace[True-] ________________
tests\test_markers.py:293: in test_marker_atom_whitespace
    assert str(marker) == 'os_name == "posix"'
E   assert '(os_name == "posix")' == 'os_name == "posix"'
E     
E     - os_name == "posix"
E     + (os_name == "posix")
E     ? +                  +
_______________ TestMarker.test_marker_atom_whitespace[True- ] ________________
tests\test_markers.py:293: in test_marker_atom_whitespace
    assert str(marker) == 'os_name == "posix"'
E   assert '(os_name == "posix")' == 'os_name == "posix"'
E     
E     - os_name == "posix"
E     + (os_name == "posix")
E     ? +                  +
_______________ TestMarker.test_marker_atom_whitespace[True-\t] _______________
tests\test_markers.py:293: in test_marker_atom_whitespace
    assert str(marker) == 'os_name == "posix"'
E   assert '(os_name == "posix")' == 'os_name == "posix"'
E     
E     - os_name == "posix"
E     + (os_name == "posix")
E     ? +                  +
______________ TestMarker.test_marker_atom_whitespace[True- \t ] ______________
tests\test_markers.py:293: in test_marker_atom_whitespace
    assert str(marker) == 'os_name == "posix"'
E   assert '(os_name == "posix")' == 'os_name == "posix"'
E     
E     - os_name == "posix"
E     + (os_name == "posix")
E     ? +                  +
___________________ TestMarker.test_parses_nesting_at_limit ___________________
tests\test_markers.py:333: in test_parses_nesting_at_limit
    assert marker == Marker('python_version >= "3"')
E   assert <Marker('(((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((((...))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))))')> == <Marker('python_version >= "3"')>
E    +  where <Marker('python_version >= "3"')> = Marker('python_version >= "3"')
_ TestMarker.test_str_repr_eq_hash[(python_version == "2.7")-python_version == "2.7"] _
tests\test_markers.py:435: in test_str_repr_eq_hash
    assert str(m) == expected
E   assert '(python_version == "2.7")' == 'python_version == "2.7"'
E     
E     - python_version == "2.7"
E     + (python_version == "2.7")
E     ? +                       +
_ TestMarker.test_str_repr_eq_hash[(python_version == "2.7" and sys_platform == "win32")-python_version == "2.7" and sys_platform == "win32"] _
tests\test_markers.py:435: in test_str_repr_eq_hash
    assert str(m) == expected
E   assert '(python_vers...m == "win32")' == 'python_versi...rm == "win32"'
E     
E     - python_version == "2.7" and sys_platform == "win32"
E     + (python_version == "2.7" and sys_platform == "win32")
E     ? +                                                   +
```

- 원인이 있는 곳을 고쳐라. 증상이 보이는 곳에 예외 처리를 덧붙이는 식으로 덮지 마라.
- 테스트 파일은 고치지 마라.
