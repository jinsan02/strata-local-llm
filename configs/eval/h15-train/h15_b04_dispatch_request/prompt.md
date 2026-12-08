기존 테스트 일부가 실패한다. 원인을 찾아 소스 코드를 고쳐라.

실패한 테스트: `tests/test_views.py::test_explicit_head`

```
================================== FAILURES ===================================
_____________________________ test_explicit_head ______________________________
tests\test_views.py:168: in test_explicit_head
    assert rv.headers["X-Method"] == "HEAD"
C:\ProgramData\anaconda3\envs\swe_flask_5014\Lib\site-packages\werkzeug\datastructures\headers.py:73: in __getitem__
    raise BadRequestKeyError(key)
E   werkzeug.exceptions.BadRequestKeyError: 400 Bad Request: The browser (or proxy) sent a request that this server could not understand.
```

- 원인이 있는 곳을 고쳐라. 증상이 보이는 곳에 예외 처리를 덧붙이는 식으로 덮지 마라.
- 테스트 파일은 고치지 마라.
