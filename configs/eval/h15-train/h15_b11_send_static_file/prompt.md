기존 테스트 일부가 실패한다. 원인을 찾아 소스 코드를 고쳐라.

실패한 테스트: `tests/test_blueprints.py::test_templates_and_static`, `tests/test_blueprints.py::test_default_static_max_age`

```
================================== FAILURES ===================================
__________________________ test_templates_and_static __________________________
tests\test_blueprints.py:187: in test_templates_and_static
    rv = client.get("/admin/static/test.txt")
C:\ProgramData\anaconda3\envs\swe_flask_5014\Lib\site-packages\werkzeug\test.py:1243: in get
    return self.open(*args, **kw)
src\flask\testing.py:223: in open
    response = super().open(
C:\ProgramData\anaconda3\envs\swe_flask_5014\Lib\site-packages\werkzeug\test.py:1197: in open
    response = self.run_wsgi_app(request.environ, buffered=buffered)
C:\ProgramData\anaconda3\envs\swe_flask_5014\Lib\site-packages\werkzeug\test.py:1069: in run_wsgi_app
    rv = run_wsgi_app(self.application, environ, buffered=buffered)
C:\ProgramData\anaconda3\envs\swe_flask_5014\Lib\site-packages\werkzeug\test.py:1345: in run_wsgi_app
    app_rv = app(environ, start_response)
src\flask\app.py:2228: in __call__
    return self.wsgi_app(environ, start_response)
src\flask\app.py:2208: in wsgi_app
    response = self.handle_exception(e)
src\flask\app.py:2205: in wsgi_app
    response = self.full_dispatch_request()
src\flask\app.py:1501: in full_dispatch_request
    rv = self.handle_user_exception(e)
src\flask\app.py:1499: in full_dispatch_request
    rv = self.dispatch_request()
src\flask\app.py:1484: in dispatch_request
    return self.ensure_sync(self.view_functions[rule.endpoint])(**view_args)
src\flask\scaffold.py:311: in send_static_file
    raise RuntimeError("'static_folder' must be set to serve static_files.")
E   RuntimeError: 'static_folder' must be set to serve static_files.
_________________________ test_default_static_max_age _________________________
tests\test_blueprints.py:239: in test_default_static_max_age
    rv = blueprint.send_static_file("index.html")
src\flask\scaffold.py:311: in send_static_file
    raise RuntimeError("'static_folder' must be set to serve static_files.")
E   RuntimeError: 'static_folder' must be set to serve static_files.
```

- 원인이 있는 곳을 고쳐라. 증상이 보이는 곳에 예외 처리를 덧붙이는 식으로 덮지 마라.
- 테스트 파일은 고치지 마라.
