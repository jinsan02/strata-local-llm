import pytest

from packaging.utils import InvalidSdistFilename, parse_sdist_filename
from packaging.version import InvalidVersion, Version


@pytest.mark.parametrize(
    ("filename", "name", "version"),
    [
        ("foo-1.0.tar.gz", "foo", "1.0"),
        ("foo-1.0.zip", "foo", "1.0"),
        ("Foo_Bar.baz-2.1rc1.tar.gz", "foo-bar-baz", "2.1rc1"),
        ("foo-bar-1.0.tar.gz", "foo-bar", "1.0"),
        ("foo-1.0+local.7.tar.gz", "foo", "1.0+local.7"),
    ],
)
def test_parse(filename, name, version):
    n, v = parse_sdist_filename(filename)
    assert n == name
    assert v == Version(version)
    assert str(v) == str(Version(version))


@pytest.mark.parametrize(
    "filename",
    ["foo-1.0.tgz", "foo-1.0.gz", "foo-1.0.whl", "foo-1.0", "foo.tar.gz", "-1.0.tar.gz", "foo-1.0.0.0.x.tar.gz", "foo-notaversion.zip"],
)
def test_invalid(filename):
    with pytest.raises(InvalidSdistFilename):
        parse_sdist_filename(filename)


def test_invalid_version_is_not_raw_invalid_version():
    try:
        parse_sdist_filename("foo-notaversion.tar.gz")
    except InvalidSdistFilename as e:
        assert isinstance(e.__cause__, InvalidVersion)
    else:
        pytest.fail("no exception")
