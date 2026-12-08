기존 테스트 파일 `tests/test_t4_config_namespace.py`에서 `Flask` 앱 인스턴스 대신 `flask.Config` 클래스를 직접 사용하여 테스트하도록 수정했습니다. 이렇게 하면 Flask 앱의 기본 설정 키들이 테스트 결과에 영향을 주는 것을 방지할 수 있습니다. 특히 `test_from_mapping_empty`와 `test_get_namespace_default_namespace` 테스트에서 이 변경이 필수적이었습니다.

### EDIT: tests/test_t4_config_namespace.py
<<<<<<< SEARCH
import flask


def test_get_namespace_basic():
    """get_namespace with default options: prefix match, trim, lowercase."""
    app = flask.Flask(__name__)
    app.config["IMAGE_STORE_TYPE"] = "fs"
    app.config["IMAGE_STORE_PATH"] = "/var/app/images"
    app.config["IMAGE_STORE_BASE_URL"] = "http://img.website.com"
    app.config["OTHER_KEY"] = "should_not_appear"

    result = app.config.get_namespace("IMAGE_STORE_")

    assert result == {
        "type": "fs",
        "path": "/var/app/images",
        "base_url": "http://img.website.com",
    }
    assert "OTHER_KEY" not in result


def test_get_namespace_no_trim():
    """get_namespace with trim_namespace=False keeps the prefix."""
    app = flask.Flask(__name__)
    app.config["IMAGE_STORE_TYPE"] = "fs"
    app.config["IMAGE_STORE_PATH"] = "/var/app/images"

    result = app.config.get_namespace("IMAGE_STORE_", trim_namespace=False)

    assert result == {
        "IMAGE_STORE_TYPE": "fs",
        "IMAGE_STORE_PATH": "/var/app/images",
    }


def test_get_namespace_no_lowercase():
    """get_namespace with lowercase=False keeps original case."""
    app = flask.Flask(__name__)
    app.config["IMAGE_STORE_TYPE"] = "fs"
    app.config["IMAGE_STORE_PATH"] = "/var/app/images"

    result = app.config.get_namespace("IMAGE_STORE_", lowercase=False)

    assert result == {
        "type": "fs",
        "path": "/var/app/images",
    }


def test_get_namespace_no_trim_no_lowercase():
    """get_namespace with trim_namespace=False and lowercase=False."""
    app = flask.Flask(__name__)
    app.config["IMAGE_STORE_TYPE"] = "fs"
    app.config["IMAGE_STORE_PATH"] = "/var/app/images"

    result = app.config.get_namespace("IMAGE_STORE_", lowercase=False, trim_namespace=False)

    assert result == {
        "IMAGE_STORE_TYPE": "fs",
        "IMAGE_STORE_PATH": "/var/app/images",
    }


def test_get_namespace_partial_prefix_excluded():
    """Keys that don't start with the namespace are excluded, even if they contain it."""
    app = flask.Flask(__name__)
    app.config["MY_IMAGE_STORE_TYPE"] = "ignored"
    app.config["SOME_IMAGE_STORE_PATH"] = "ignored"
    app.config["IMAGE_STORE_TYPE"] = "fs"

    result = app.config.get_namespace("IMAGE_STORE_")

    assert result == {"type": "fs"}
    assert "MY_IMAGE_STORE_TYPE" not in result
    assert "SOME_IMAGE_STORE_PATH" not in result


def test_get_namespace_empty_result():
    """get_namespace returns empty dict when no keys match."""
    app = flask.Flask(__name__)
    app.config["OTHER_KEY"] = "value"

    result = app.config.get_namespace("NONEXISTENT_")

    assert result == {}


def test_get_namespace_default_namespace():
    """get_namespace with empty string namespace returns all keys (lowercased, trimmed)."""
    app = flask.Flask(__name__)
    app.config["MY_KEY"] = "value"

    result = app.config.get_namespace("")

    assert result == {"my_key": "value"}


def test_from_mapping_with_dict():
    """from_mapping accepts a mapping and only adds uppercase keys."""
    app = flask.Flask(__name__)
    result = app.config.from_mapping({"SECRET_KEY": "secret", "lowercase_key": "ignored"})

    assert result is True
    assert app.config["SECRET_KEY"] == "secret"
    assert "lowercase_key" not in app.config


def test_from_mapping_with_kwargs():
    """from_mapping accepts keyword arguments and only adds uppercase keys."""
    app = flask.Flask(__name__)
    result = app.config.from_mapping(SECRET_KEY="secret", lowercase_key="ignored")

    assert result is True
    assert app.config["SECRET_KEY"] == "secret"
    assert "lowercase_key" not in app.config


def test_from_mapping_with_both_mapping_and_kwargs():
    """from_mapping accepts both a mapping and keyword arguments."""
    app = flask.Flask(__name__)
    result = app.config.from_mapping({"SECRET_KEY": "secret"}, DEBUG=True)

    assert result is True
    assert app.config["SECRET_KEY"] == "secret"
    assert app.config["DEBUG"] is True


def test_from_mapping_none_mapping():
    """from_mapping with None mapping and kwargs works."""
    app = flask.Flask(__name__)
    result = app.config.from_mapping(None, SECRET_KEY="secret")

    assert result is True
    assert app.config["SECRET_KEY"] == "secret"


def test_from_mapping_empty():
    """from_mapping with no arguments returns True and doesn't change config."""
    app = flask.Flask(__name__)
    result = app.config.from_mapping()

    assert result is True
    assert len(app.config) == 0  # only default keys


def test_from_mapping_returns_true():
    """from_mapping always returns True."""
    app = flask.Flask(__name__)
    result = app.config.from_mapping({"SECRET_KEY": "secret"})
    assert result is True

    result = app.config.from_mapping()
    assert result is True

    result = app.config.from_mapping(None)
    assert result is True
=======
import flask


def test_get_namespace_basic():
    """get_namespace with default options: prefix match, trim, lowercase."""
    config = flask.Config("/tmp")
    config["IMAGE_STORE_TYPE"] = "fs"
    config["IMAGE_STORE_PATH"] = "/var/app/images"
    config["IMAGE_STORE_BASE_URL"] = "http://img.website.com"
    config["OTHER_KEY"] = "should_not_appear"

    result = config.get_namespace("IMAGE_STORE_")

    assert result == {
        "type": "fs",
        "path": "/var/app/images",
        "base_url": "http://img.website.com",
    }
    assert "OTHER_KEY" not in result


def test_get_namespace_no_trim():
    """get_namespace with trim_namespace=False keeps the prefix."""
    config = flask.Config("/tmp")
    config["IMAGE_STORE_TYPE"] = "fs"
    config["IMAGE_STORE_PATH"] = "/var/app/images"

    result = config.get_namespace("IMAGE_STORE_", trim_namespace=False)

    assert result == {
        "IMAGE_STORE_TYPE": "fs",
        "IMAGE_STORE_PATH": "/var/app/images",
    }


def test_get_namespace_no_lowercase():
    """get_namespace with lowercase=False keeps original case."""
    config = flask.Config("/tmp")
    config["IMAGE_STORE_TYPE"] = "fs"
    config["IMAGE_STORE_PATH"] = "/var/app/images"

    result = config.get_namespace("IMAGE_STORE_", lowercase=False)

    assert result == {
        "type": "fs",
        "path": "/var/app/images",
    }


def test_get_namespace_no_trim_no_lowercase():
    """get_namespace with trim_namespace=False and lowercase=False."""
    config = flask.Config("/tmp")
    config["IMAGE_STORE_TYPE"] = "fs"
    config["IMAGE_STORE_PATH"] = "/var/app/images"

    result = config.get_namespace("IMAGE_STORE_", lowercase=False, trim_namespace=False)

    assert result == {
        "IMAGE_STORE_TYPE": "fs",
        "IMAGE_STORE_PATH": "/var/app/images",
    }


def test_get_namespace_partial_prefix_excluded():
    """Keys that don't start with the namespace are excluded, even if they contain it."""
    config = flask.Config("/tmp")
    config["MY_IMAGE_STORE_TYPE"] = "ignored"
    config["SOME_IMAGE_STORE_PATH"] = "ignored"
    config["IMAGE_STORE_TYPE"] = "fs"

    result = config.get_namespace("IMAGE_STORE_")

    assert result == {"type": "fs"}
    assert "MY_IMAGE_STORE_TYPE" not in result
    assert "SOME_IMAGE_STORE_PATH" not in result


def test_get_namespace_empty_result():
    """get_namespace returns empty dict when no keys match."""
    config = flask.Config("/tmp")
    config["OTHER_KEY"] = "value"

    result = config.get_namespace("NONEXISTENT_")

    assert result == {}


def test_get_namespace_default_namespace():
    """get_namespace with empty string namespace returns all keys (lowercased, trimmed)."""
    config = flask.Config("/tmp")
    config["MY_KEY"] = "value"

    result = config.get_namespace("")

    assert result == {"my_key": "value"}


def test_from_mapping_with_dict():
    """from_mapping accepts a mapping and only adds uppercase keys."""
    config