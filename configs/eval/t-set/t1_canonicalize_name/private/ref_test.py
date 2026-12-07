import pytest

from packaging.utils import InvalidName, canonicalize_name, is_normalized_name


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Django", "django"),
        ("oslo.concurrency", "oslo-concurrency"),
        ("zope_interface", "zope-interface"),
        ("A__B..C", "a-b-c"),
        ("foo-_.bar", "foo-bar"),
        ("requests", "requests"),
        ("_not_legal", "-not-legal"),
    ],
)
def test_canonicalize_name(name, expected):
    assert canonicalize_name(name) == expected


def test_validate_accepts_valid_name():
    assert canonicalize_name("Foo.Bar_baz", validate=True) == "foo-bar-baz"
    assert canonicalize_name("a", validate=True) == "a"


@pytest.mark.parametrize("name", ["_leading", "trailing-", "foo.", "bad name", ""])
def test_validate_rejects_invalid_name(name):
    with pytest.raises(InvalidName):
        canonicalize_name(name, validate=True)


def test_without_validate_invalid_name_is_normalized():
    assert canonicalize_name("trailing-") == "trailing-"


@pytest.mark.parametrize("name", ["requests", "foo-bar", "a1-2b"])
def test_is_normalized_true(name):
    assert is_normalized_name(name) is True


@pytest.mark.parametrize("name", ["Django", "foo_bar", "foo.bar", "foo--bar", "-foo", "foo-", "foo-Bar"])
def test_is_normalized_false(name):
    assert is_normalized_name(name) is False
