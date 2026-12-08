기존 테스트 일부가 실패한다. 원인을 찾아 소스 코드를 고쳐라.

실패한 테스트: `tests/test_blueprints.py::test_template_test`, `tests/test_blueprints.py::test_add_template_test`, `tests/test_blueprints.py::test_template_test_with_name`, `tests/test_blueprints.py::test_add_template_test_with_name`

```
================================== FAILURES ===================================
_____________________________ test_template_test ______________________________
tests\test_blueprints.py:501: in test_template_test
    assert "is_boolean" in app.jinja_env.tests.keys()
E   AssertionError: assert 'is_boolean' in dict_keys(['odd', 'even', 'divisibleby', 'defined', 'undefined', 'filter', 'test', 'none', 'boolean', 'false', 'true',...in', '==', 'eq', 'equalto', '!=', 'ne', '>', 'gt', 'greaterthan', 'ge', '>=', '<', 'lt', 'lessthan', '<=', 'le', None])
E    +  where dict_keys(['odd', 'even', 'divisibleby', 'defined', 'undefined', 'filter', 'test', 'none', 'boolean', 'false', 'true',...in', '==', 'eq', 'equalto', '!=', 'ne', '>', 'gt', 'greaterthan', 'ge', '>=', '<', 'lt', 'lessthan', '<=', 'le', None]) = <built-in method keys of dict object at 0x000001F6DDA088C0>()
E    +    where <built-in method keys of dict object at 0x000001F6DDA088C0> = {'odd': <function test_odd at 0x000001F6DD565A80>, 'even': <function test_even at 0x000001F6DD565C60>, 'divisibleby': <function test_divisibleby at 0x000001F6DD565D00>, 'defined': <function test_defined at 0x000001F6DD565DA0>, ...}.keys
E    +      where {'odd': <function test_odd at 0x000001F6DD565A80>, 'even': <function test_even at 0x000001F6DD565C60>, 'divisibleby': <function test_divisibleby at 0x000001F6DD565D00>, 'defined': <function test_defined at 0x000001F6DD565DA0>, ...} = <flask.templating.Environment object at 0x000001F6DDA0A850>.tests
E    +        where <flask.templating.Environment object at 0x000001F6DDA0A850> = <Flask 'flask_test'>.jinja_env
___________________________ test_add_template_test ____________________________
tests\test_blueprints.py:514: in test_add_template_test
    assert "is_boolean" in app.jinja_env.tests.keys()
E   AssertionError: assert 'is_boolean' in dict_keys(['odd', 'even', 'divisibleby', 'defined', 'undefined', 'filter', 'test', 'none', 'boolean', 'false', 'true',...in', '==', 'eq', 'equalto', '!=', 'ne', '>', 'gt', 'greaterthan', 'ge', '>=', '<', 'lt', 'lessthan', '<=', 'le', None])
E    +  where dict_keys(['odd', 'even', 'divisibleby', 'defined', 'undefined', 'filter', 'test', 'none', 'boolean', 'false', 'true',...in', '==', 'eq', 'equalto', '!=', 'ne', '>', 'gt', 'greaterthan', 'ge', '>=', '<', 'lt', 'lessthan', '<=', 'le', None]) = <built-in method keys of dict object at 0x000001F6DD90BF80>()
E    +    where <built-in method keys of dict object at 0x000001F6DD90BF80> = {'odd': <function test_odd at 0x000001F6DD565A80>, 'even': <function test_even at 0x000001F6DD565C60>, 'divisibleby': <function test_divisibleby at 0x000001F6DD565D00>, 'defined': <function test_defined at 0x000001F6DD565DA0>, ...}.keys
E    +      where {'odd': <function test_odd at 0x000001F6DD565A80>, 'even': <function test_even at 0x000001F6DD565C60>, 'divisibleby': <function test_divisibleby at 0x000001F6DD565D00>, 'defined': <function test_defined at 0x000001F6DD565DA0>, ...} = <flask.templating.Environment object at 0x000001F6DD9D2710>.tests
E    +        where <flask.templating.Environment object at 0x000001F6DD9D2710> = <Flask 'flask_test'>.jinja_env
________________________ test_template_test_with_name _________________________
tests\test_blueprints.py:528: in test_template_test_with_name
    assert app.jinja_env.tests["boolean"] == is_boolean
E   assert <function test_boolean at 0x000001F6DD5660C0> == <function test_template_test_with_name.<locals>.is_boolean at 0x000001F6DD66C680>
______________________ test_add_template_test_with_name _______________________
tests\test_blueprints.py:541: in test_add_template_test_with_name
    assert app.jinja_env.tests["boolean"] == is_boolean
E   assert <function test_boolean at 0x000001F6DD5660C0> == <function test_add_template_test_with_name.<locals>.is_boolean at 0x000001F6DDB1A980>
```

- 원인이 있는 곳을 고쳐라. 증상이 보이는 곳에 예외 처리를 덧붙이는 식으로 덮지 마라.
- 테스트 파일은 고치지 마라.
