import pytest

from packaging.version import Version


@pytest.mark.parametrize(
    ("v", "public", "base", "local"),
    [
        ("1.2.3", "1.2.3", "1.2.3", None),
        ("1.2.3+abc.5", "1.2.3", "1.2.3", "abc.5"),
        ("1!1.2.3.dev1", "1!1.2.3.dev1", "1!1.2.3", None),
        ("2!1.0a1.post2+x", "2!1.0a1.post2", "2!1.0", "x"),
        ("1.0rc1", "1.0rc1", "1.0", None),
    ],
)
def test_public_base_local(v, public, base, local):
    ver = Version(v)
    assert ver.public == public
    assert ver.base_version == base
    assert ver.local == local


@pytest.mark.parametrize(
    ("v", "pre", "post", "dev"),
    [
        ("1.0", False, False, False),
        ("1.0a1", True, False, False),
        ("1.0.dev0", True, False, True),
        ("1.0.dev1", True, False, True),
        ("1.0.post0", False, True, False),
        ("1.0.post1", False, True, False),
        ("1.0rc1.post0.dev0", True, True, True),
        ("1.0+local", False, False, False),
    ],
)
def test_release_flags(v, pre, post, dev):
    ver = Version(v)
    assert ver.is_prerelease is pre
    assert ver.is_postrelease is post
    assert ver.is_devrelease is dev


@pytest.mark.parametrize(
    ("v", "major", "minor", "micro"),
    [
        ("1", 1, 0, 0),
        ("1.2", 1, 2, 0),
        ("1.2.3", 1, 2, 3),
        ("4.5.6.7", 4, 5, 6),
        ("2!3.4.5", 3, 4, 5),
    ],
)
def test_major_minor_micro(v, major, minor, micro):
    ver = Version(v)
    assert (ver.major, ver.minor, ver.micro) == (major, minor, micro)
