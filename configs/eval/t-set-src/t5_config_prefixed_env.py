import os

import pytest

from flask.config import Config


@pytest.fixture
def env(monkeypatch):
    for k in list(os.environ):
        if k.startswith(("FLASK", "APP")):
            monkeypatch.delenv(k, raising=False)
    return monkeypatch


def test_default_prefix_and_types(env):
    env.setenv("FLASK_STRING", "hello")
    env.setenv("FLASK_INT", "1")
    env.setenv("FLASK_BOOL", "true")
    env.setenv("FLASK_LIST", "[1, 2]")
    env.setenv("FLASK_DICT", '{"a": 1}')
    env.setenv("FLASKX_NO", "1")
    env.setenv("APP_NO", "1")
    c = Config(".")
    assert c.from_prefixed_env() is True
    assert dict(c) == {"STRING": "hello", "INT": 1, "BOOL": True, "LIST": [1, 2], "DICT": {"a": 1}}


def test_custom_prefix(env):
    env.setenv("APP_A", "2")
    env.setenv("FLASK_B", "3")
    c = Config(".")
    c.from_prefixed_env("APP")
    assert dict(c) == {"A": 2}


def test_custom_loads_and_errors(env):
    env.setenv("FLASK_A", "x")
    env.setenv("FLASK_B", "y")

    def loads(v):
        if v == "y":
            raise TypeError("nope")
        return v.upper()

    c = Config(".")
    c.from_prefixed_env(loads=loads)
    assert dict(c) == {"A": "X", "B": "y"}


def test_nested(env):
    env.setenv("FLASK_EXIST__OK", "other")   # Windows 는 환경 변수 이름을 대문자로 바꾼다
    env.setenv("FLASK_NEW__K", "1")
    c = Config(".")
    c["EXIST"] = {"keep": True}
    c.from_prefixed_env()
    assert c["EXIST"] == {"keep": True, "OK": "other"}
    assert c["NEW"] == {"K": 1}


def test_sorted_order(env):
    env.setenv("FLASK_A", '{"x": 1}')
    env.setenv("FLASK_A__Y", "2")
    c = Config(".")
    c.from_prefixed_env()
    assert c["A"] == {"x": 1, "Y": 2}
