### EDIT: tests/test_h15_t04_fast_match.py
<<<<<<< SEARCH
>>>>>>> REPLACE
import pytest
from packaging.specifiers import Specifier, _fast_match
from packaging.version import Version


class TestFastMatchDeferral:
    """_fast_match returns None for operators/inputs that must use the range path."""

    @pytest.mark.parametrize(
        "spec",
        ["===1.0", "~=1.0", "==1.*", "!=1.*", "==2.0.*", "!=0.1.*"],
    )
    def test_defers_to_range_path(self, spec: str) -> None:
        assert _fast_match(Specifier(spec), Version("1.0")) is None

    @pytest.mark.parametrize("op", [">=", "<=", "==", "!=", "<", ">"])
    def test_defers_for_local_version(self, op: str) -> None:
        assert _fast_match(Specifier(f"{op}1.0"), Version("1.0+local")) is None
        assert _fast_match(Specifier(f"{op}1.0"), Version("1.0+abc.def")) is None


class TestFastMatchDirectOperators:
    """_fast_match directly returns bool for >=, <=, ==, != without local/wildcard."""

    @pytest.mark.parametrize(
        "spec, version, expected",
        [
            (">=1.0", "1.0", True),
            (">=1.0", "1.1", True),
            (">=1.0", "0.9", False),
            (">=1.0", "1.0.0", True),
            (">=1.0", "1.0a0", True),
            (">=1.0", "1.0.dev0", True),
            (">=1.0", "1.0.post0", True),
            (">=1!1.0", "1!1.0", True),
            (">=1!1.0", "1!2.0", True),
            (">=1!1.0", "2!1.0", False),
            (">=0.0", "0.0", True),
            (">=0.0", "0.0.0", True),
            (">=0", "0.0", True),
            ("<=1.0", "1.0", True),
            ("<=1.0", "0.9", True),
            ("<=1.0", "1.1", False),
            ("<=1.0", "1.0.0", True),
            ("==1.0", "1.0", True),
            ("==1.0", "1.0.0", True),
            ("==1.0", "1.0.0.0", True),
            ("==1.0", "1.1", False),
            ("==1.0", "0.9", False),
            ("==1!1.0", "1!1.0", True),
            ("==1!1.0", "2!1.0", False),
            ("==0.0", "0.0.0", True),
            ("==0", "0.0", True),
            ("!=1.0", "1.0", False),
            ("!=1.0", "1.1", True),
            ("!=1.0", "0.9", True),
            ("!=1.0", "1.0.0", False),
            ("!=1.0", "1.0a0", True),
            ("!=1.0", "1.0.post1", True),
            ("!=1.0", "1.0.dev0", True),
        ],
    )
    def test_ge_le_eq_ne(self, spec: str, version: str, expected: bool) -> None:
        assert _fast_match(Specifier(spec), Version(version)) == expected


class TestFastMatchLessGreaterDifferentFamily:
    """< and > fall back to direct comparison when epoch or trimmed release differs."""

    @pytest.mark.parametrize(
        "spec, version, expected",
        [
            ("<1.0", "0.9", True),
            ("<1.0", "1.1", False),
            ("<1.0", "0.9.9", True),
            (">1.0", "0.9", False),
            (">1.0", "1.1", True),
            (">1.0", "1.1.0", True),
            ("<1!1.0", "1!0.9", True),
            ("<1!1.0", "1!2.0", False),
            (">1!1.0", "1!0.9", False),
            (">1!1.0", "1!2.0", True),
            ("<0.0", "0.0.0", False),
            (">0.0", "0.0.0", False),
            ("<1.0.0", "1.0", False),
            (">1.0.0", "1.0", False),
            ("<2.0", "1.99", True),
            (">2.0", "1.99", False),
        ],
    )
    def test_different_epoch_or_release(self, spec: str, version: str, expected: bool) -> None:
        assert _fast_match(Specifier(spec), Version(version)) == expected


class TestFastMatchLessGreaterSameFamily:
    """< and > carve out pre/dev/post segments when epoch and trimmed release match."""

    @pytest.mark.parametrize(
        "spec, version, expected",
        [
            # <1.0 (final) -> < 1.0.dev0
            ("<1.0", "1.0", False),
            ("<1.0", "1.0a0", False),
            ("<1.0", "1.0.dev0", False),
            ("<1.0", "1.0.post0", False),
            ("<1.0", "0.9", True),
            ("<1.0", "1.1", False),
            # <1.0a0 (pre) -> direct comparison
            ("<1.0a0", "1.0a0", False),
            ("<1.0a0", "1.0a1", False),
            ("<1.0a0", "1.0.dev0", True),
            ("<1.0a0", "1.0", False),
            ("<1.0a0", "0.9", True),
            # <1.0.dev0 (dev) -> direct comparison
            ("<1.0.dev0", "1.0.dev0", False),
            ("<1.0.dev0", "1.0.dev1", False),
            ("<1.0.dev0", "1.0a0", True),
            ("<1.0.dev0", "1.0", False),
            ("<1.0.dev0", "0.9", True),
            # <1.0.post0 (post) -> defer (None)
            ("<1.0.post0", "1.0.post0", None),
            ("<1.0.post0", "1.0", None),
            ("<1.0.post0", "1.0a0", None),
        ],
    )
    def test_less_than_same_release(self, spec: str, version: str, expected: bool | None) -> None:
        assert _fast_match(Specifier(spec), Version(version)) == expected

    @pytest.mark.parametrize(
        "spec, version, expected",
        [
            # >1.0 (final) -> excludes post-releases of 1.0
            (">1.0", "1.0", False),
            (">1.0", "1.0a0", False),
            (">1.0", "1.0.dev0", False),
            (">1.0", "1.0.post0", False),
            (">1.0", "1.0.post1", False),
            (">1.0", "1.0a1", True),
            (">1.0", "1.1", True),
            (">1.0", "0.9", False),
            # >1.0a0 (pre) -> excludes post-releases of 1.0a0
            (">1.0a0", "1.0a0", False),
            (">1.0a0", "1.0a0.post1", False),
            (">1.0a0", "1.0a1", True),
            (">1.0a0", "1.0", False),
            (">1.0a0", "0.9", False),
            # >1.0.dev0 (dev)