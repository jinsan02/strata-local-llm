기존 테스트 일부가 실패한다. 원인을 찾아 소스 코드를 고쳐라.

실패한 테스트: `tests/test_blueprints.py::test_templates_and_static`, `tests/test_blueprints.py::test_templates_list`, `tests/test_views.py::test_view_provide_automatic_options_attr`

```
================================== FAILURES ===================================
__________________________ test_templates_and_static __________________________
tests\test_blueprints.py:177: in test_templates_and_static
    from blueprintapp import app
tests\test_apps\blueprintapp\__init__.py:3: in <module>
    app = Flask(__name__)
src\flask\app.py:380: in __init__
    super().__init__(
src\flask\scaffold.py:89: in __init__
    self.static_url_path = static_url_path
src\flask\scaffold.py:274: in static_url_path
    value = value.rstrip("/")
E   AttributeError: 'NoneType' object has no attribute 'rstrip'
_____________________________ test_templates_list _____________________________
tests\test_blueprints.py:248: in test_templates_list
    from blueprintapp import app
tests\test_apps\blueprintapp\__init__.py:3: in <module>
    app = Flask(__name__)
src\flask\app.py:380: in __init__
    super().__init__(
src\flask\scaffold.py:89: in __init__
    self.static_url_path = static_url_path
src\flask\scaffold.py:274: in static_url_path
    value = value.rstrip("/")
E   AttributeError: 'NoneType' object has no attribute 'rstrip'
__________________ test_view_provide_automatic_options_attr ___________________
tests\test_views.py:102: in test_view_provide_automatic_options_attr
    app = flask.Flask(__name__)
src\flask\app.py:380: in __init__
    super().__init__(
src\flask\scaffold.py:89: in __init__
    self.static_url_path = static_url_path
src\flask\scaffold.py:274: in static_url_path
    value = value.rstrip("/")
E   AttributeError: 'NoneType' object has no attribute 'rstrip'
```

- 원인이 있는 곳을 고쳐라. 증상이 보이는 곳에 예외 처리를 덧붙이는 식으로 덮지 마라.
- 테스트 파일은 고치지 마라.
