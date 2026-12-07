from flask.config import Config


def make():
    c = Config(".")
    c.update({"IMAGE_STORE_TYPE": "fs", "IMAGE_STORE_PATH": "/x", "OTHER_IMAGE_STORE_X": 1, "FOO": 2})
    return c


def test_default_lower_and_trim():
    assert make().get_namespace("IMAGE_STORE_") == {"type": "fs", "path": "/x"}


def test_no_lowercase():
    assert make().get_namespace("IMAGE_STORE_", lowercase=False) == {"TYPE": "fs", "PATH": "/x"}


def test_no_trim():
    assert make().get_namespace("IMAGE_STORE_", trim_namespace=False) == {"image_store_type": "fs", "image_store_path": "/x"}


def test_no_lower_no_trim():
    got = make().get_namespace("IMAGE_STORE_", lowercase=False, trim_namespace=False)
    assert got == {"IMAGE_STORE_TYPE": "fs", "IMAGE_STORE_PATH": "/x"}


def test_no_match():
    assert make().get_namespace("NOPE_") == {}


def test_from_mapping_upper_only():
    c = Config(".")
    assert c.from_mapping({"A": 1, "b": 2, "Cc": 3}) is True
    assert dict(c) == {"A": 1}


def test_from_mapping_kwargs():
    c = Config(".")
    c.from_mapping({"A": 1}, B=2, low=3)
    assert dict(c) == {"A": 1, "B": 2}


def test_from_mapping_kwargs_override():
    c = Config(".")
    c.from_mapping({"A": 1}, A=5)
    assert c["A"] == 5
