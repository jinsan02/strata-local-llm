# This file is dual licensed under the terms of the Apache License, Version
# 2.0, and the BSD License. See the LICENSE file in the root of this repository
# for complete details.

from __future__ import annotations

import operator
import pickle
from copy import copy, deepcopy
from typing import TYPE_CHECKING

import pytest

from packaging import ranges
from packaging._ranges import (
    NEG_INF,
    POS_INF,
    BoundaryKind,
    BoundaryVersion,
    LowerBound,
    UpperBound,
)
from packaging.ranges import _MAX_EXCLUSION_RUN, RangeRelation, VersionRange
from packaging.specifiers import Specifier, SpecifierSet
from packaging.version import InvalidVersion, Version

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from typing_extensions import Self

    from packaging._ranges import Interval


def vr(spec: str, prereleases: bool | None = None) -> VersionRange:
    return SpecifierSet(spec, prereleases=prereleases).to_range()


























class TestToSpecifierSet:
    @pytest.mark.parametrize(
        "spec",
        [
            ">=1.0,<2.0",
            "!=1.5",
            "==1.2.*",
            ">=1.0",
            "<2.0",
            ">1.0",
            "<=1.0",
            "~=1.4.2",
            "==1.0",
            "==1.0+local",
            "!=1.5+local",
            "",
            ">=1.0,<2.0,!=1.4,!=1.6",
            # Pre-release-bearing bounds that once failed to re-encode: a
            # ``.dev0`` lower, a post-release boundary, and a dev0 upper.
            ">=3.8.dev0,<3.14",
            ">3.8.post1",
            "<3.8.post1",
            ">=3.8,<3.14.dev0",
            # Family-base lowers recovered as ``>=P,!=P.*`` / ``!=P.*``.
            ">=3,!=3.*",
            ">=3.8,!=3.8.*",
            "!=0.*",
            "!=0.0.*",
            "!=0.dev0",
            # An AFTER_LOCALS(dev0) lower and a wildcard-chain + dev0-point gap.
            "!=3.8.dev0,==3.8.*",
            "!=3.9.dev0,!=3.8.*",
        ],
    )
    def test_roundtrip(self, spec: str) -> None:
        r = vr(spec)
        recovered = r.to_specifier_set()
        assert recovered is not None
        assert recovered.to_range() == r






















    def test_recovery_caps_long_dev_runs(self) -> None:
        # Long dev runs use a compact specifier or fail recovery.
        dev = _MAX_EXCLUSION_RUN
        anchor = vr(f">=1.dev{dev},!=1.dev{dev}").to_specifier_set()
        assert str(anchor) == f"!=1.dev{dev},>=1.dev{dev}"
        assert (
            str(vr(f">=1!0.dev{dev},!=1!0.dev{dev},<1!1").to_specifier_set())
            == f"!=1!0.dev{dev},<1!1.dev0,>=1!0.dev{dev}"
        )
        assert (~vr(f">=1.0,<=1.0.post0.dev{dev}")).to_specifier_set() is None
        assert (~vr(f">=1.dev0,<=2.dev{dev}")).to_specifier_set() is None









    @pytest.mark.parametrize(
        ("spec", "expected"),
        [
            # Family-base ``.dev0`` lowers recover without a synthetic prerelease.
            (">=3,!=3.*", "!=3.*,>=3"),
            (">=3.8,!=3.8.*", "!=3.8.*,>=3.8"),
            # At the floor the ``>=P`` half is redundant.
            ("!=0.*", "!=0.*"),
            ("!=0.0.*", "!=0.0.*"),
            ("!=0.dev0", "!=0.dev0"),
            (">3.8.post1", ">3.8.post1"),
            ("<3.8.post1", "<3.8.post1"),
            # AFTER_LOCALS(dev0) lower, then a wildcard-chain + dev0-point gap.
            ("!=3.8.dev0,==3.8.*", "!=3.7.*,!=3.8.dev0,<3.9,>=3.7"),
            ("!=3.9.dev0,!=3.8.*", "!=3.8.*,!=3.9.dev0"),
        ],
    )
    def test_prerelease_free_recovery_form(self, spec: str, expected: str) -> None:
        # With an empty opt-in region the encoder must avoid a synthetic
        # ``.dev0`` so the recovered set opts no pre-release in either.
        recovered = vr(spec).to_specifier_set()
        assert recovered is not None
        assert str(recovered) == expected
        assert recovered.to_range() == vr(spec)












    def test_floor_dev_run_roundtrips(self) -> None:
        # ``!=0.dev0,!=0.dev1`` excludes the two least versions, leaving the lone
        # ``(AFTER_LOCALS(0.dev1), +inf)`` interval, which recovers the floor run.
        r = vr("!=0.dev0,!=0.dev1")
        recovered = r.to_specifier_set()
        assert recovered is not None
        assert str(recovered) == "!=0.dev0,!=0.dev1"
        assert recovered.to_range() == r




    def test_leading_interval_post_dev_collapse_recovers(self) -> None:
        # Adjacent exclusions collapse into the leading interval's lower
        # (``(AFTER_LOCALS(1.0.post0.dev0), +inf)``). Anchoring at the
        # prerelease-free base 1.0 recovers ``>=1.0,!=1.0,!=1.0.post0.dev0``.
        r = vr(">=1.0,!=1.0,!=1.0.post0.dev0")
        recovered = r.to_specifier_set()
        assert recovered is not None
        assert str(recovered) == "!=1.0,!=1.0.post0.dev0,>=1.0"
        assert recovered.to_range() == r

    def test_release_base_dev_floor_recovers(self) -> None:
        # ``==1.0.*`` minus its two least dev releases leaves an
        # ``AFTER_LOCALS(1.0.dev1)`` lower, recovered via the ``!=0.*`` family
        # floor plus the dev run.
        r = vr("==1.0.*,!=1.0.dev0,!=1.0.dev1")
        recovered = r.to_specifier_set()
        assert recovered is not None
        assert str(recovered) == "!=0.*,!=1.0.dev0,!=1.0.dev1,<1.1"
        assert recovered.to_range() == r



    def test_prerelease_dev_singleton_no_opt_in_none(self) -> None:
        # ``~(!=1.0a1.dev1)`` is the singleton ``{1.0a1.dev1}`` with no opt-in
        # region; a specifier for this pre-release singleton would opt it in.
        r = ~vr("!=1.0a1.dev1")
        assert not r.is_empty
        assert r._pre_region == ()
        assert r.to_specifier_set() is None



# Boundary-sensitive specs and versions exercising the union / complement /
# empty-check / encoder edge branches deterministically.
_GRID_SPECS = [
    "",
    ">=1.0,<2.0",
    "!=1.5",
    "~=1.4.2",
    "==1.*",
    "==2.*",
    "==2.0.*",
    "==1.2.*",
    "==1.2.3.*",
    "!=1.0",
    "!=1.5.*",
    ">1.0.post1",
    "<=1.0.post2",
    "==1.0+local",
    "!=1.0+local",
    ">=1.0a1",
    "<1.0rc1",
    "==2!1.0",
    ">=2!1.0",
    "<2!1.0",
    ">=1.0.dev0",
    "!=1.0.dev0",
    "==1.0.dev0",
    "!=1.0a1",
    "<1.0",
    ">1.0",
    "===wat",
    "===1.0",
]

_GRID_VERSIONS = [
    "0.dev0",
    "0",
    "1.0.dev0",
    "1.0a1",
    "1.0rc1",
    "1.0",
    "1.0+local",
    "1.0.post0",
    "1.0.post1",
    "1.0.post2",
    "1.0.1",
    "1.2",
    "1.2.3",
    "1.4.2",
    "1.4.9",
    "1.5",
    "1.5.1",
    "1.6",
    "2.0.dev0",
    "2.0",
    "2!1.0",
    "3.0",
]


_GRID_RANGES = [SpecifierSet(s).to_range() for s in _GRID_SPECS]
_GRID_VERSION_OBJS = [Version(v) for v in _GRID_VERSIONS]


class TestAlgebraInvariants:
    """Membership invariants over an exhaustive small grid.

    Every range here is autodetect (configured policy None), so ``contains``
    on a :class:`Version` reduces to pure bounds membership and the set-algebra
    identities hold exactly.
    """

    def _same_versions(self, a: VersionRange, b: VersionRange) -> bool:
        return all((v in a) == (v in b) for v in _GRID_VERSION_OBJS)















BoundInput = tuple[str, bool]


def bound_value(text: str) -> Version | BoundaryVersion | None:
    """Parse a version or boundary without building a comparison key."""
    # An empty string is unbounded; /L and /P mean after locals and after posts.
    if not text:
        return None

    version, _, suffix = text.partition("/")
    if not suffix:
        return Version(version)

    kind = BoundaryKind.AFTER_LOCALS if suffix == "L" else BoundaryKind.AFTER_POSTS
    return BoundaryVersion(Version(version), kind)


def warm_key(bound: LowerBound | UpperBound) -> None:
    """Build a plain version's comparison key, leaving other endpoints alone."""
    if isinstance(bound.version, Version):
        hash(bound.version)


# Expected order is negative, zero or positive, as in a three-way comparison.
LOWER_BOUND_ORDER: list[tuple[BoundInput, BoundInput, int]] = [
    (("", False), ("", False), 0),
    (("", False), ("1.0", True), -1),
    (("1.0", True), ("", False), 1),
    (("1.0", True), ("2.0", True), -1),
    (("2.0", True), ("1.0", True), 1),
    (("1.0", True), ("1.0", False), -1),
    (("1.0", False), ("1.0", True), 1),
    (("1.0", True), ("1.0", True), 0),
    (("1.0", False), ("1.0", False), 0),
    (("1.0+local", True), ("1.0+local", False), -1),
    (("1.0", True), ("1.0/L", False), -1),
    (("1.0/L", False), ("1.0", True), 1),
    (("1.0/L", False), ("1.0/P", False), -1),
    (("1.0/P", False), ("1.0/L", False), 1),
    (("1.0/L", True), ("1.0/L", False), -1),
    (("1.0/L", False), ("1.0/L", False), 0),
    (("1.0/L", False), ("2.0", True), -1),
    (("2.0", True), ("1.0/L", False), 1),
]

# Upper bounds reverse the ordering of infinity and inclusivity.
UPPER_BOUND_ORDER: list[tuple[BoundInput, BoundInput, int]] = [
    (("", False), ("", False), 0),
    (("", False), ("1.0", True), 1),
    (("1.0", True), ("", False), -1),
    (("1.0", True), ("2.0", True), -1),
    (("2.0", True), ("1.0", True), 1),
    (("1.0", False), ("1.0", True), -1),
    (("1.0", True), ("1.0", False), 1),
    (("1.0", True), ("1.0", True), 0),
    (("1.0", False), ("1.0", False), 0),
    (("1.0+local", False), ("1.0+local", True), -1),
    (("1.0", True), ("1.0/L", True), -1),
    (("1.0/L", True), ("1.0", True), 1),
    (("1.0/L", True), ("1.0/P", True), -1),
    (("1.0/P", True), ("1.0/L", True), 1),
    (("1.0/L", False), ("1.0/L", True), -1),
    (("1.0/L", True), ("1.0/L", True), 0),
    (("1.0/L", True), ("2.0", False), -1),
    (("2.0", False), ("1.0/L", True), 1),
]














class DerivedRange(VersionRange):
    extra: list[int]
    owner: VersionRange






class SlottedRange(VersionRange):
    __slots__ = ("__label", "optional", "owner")
    owner: VersionRange

    def set_label(self, value: list[str]) -> None:
        self.__label = value

    def get_label(self) -> list[str]:
        return self.__label


class InheritedSlottedRange(SlottedRange):
    __slots__ = ("tag",)
    tag: str


class MixedSlottedRange(SlottedRange):
    tag: str


class StateHookRange(VersionRange):
    label: list[str]
    owner: VersionRange

    def __getstate__(self) -> tuple[list[str], VersionRange]:
        return self.label, self.owner

    def __setstate__(self, state: tuple[list[str], VersionRange]) -> None:
        self.label, self.owner = state






@pytest.fixture(params=["copy", "deepcopy", *range(2, pickle.HIGHEST_PROTOCOL + 1)])
def roundtrip_range(
    request: pytest.FixtureRequest,
) -> Callable[[VersionRange], VersionRange]:
    operation: object = request.param

    def roundtrip(value: VersionRange) -> VersionRange:
        if operation == "copy":
            return copy(value)
        if operation == "deepcopy":
            return deepcopy(value)
        assert isinstance(operation, int)

        result = pickle.loads(pickle.dumps(value, operation))
        assert isinstance(result, VersionRange)
        return result

    return roundtrip


class CachedRange(VersionRange):
    """Recreate a transient cache in __new__."""

    label: str
    cache: dict[str, str]

    def __new__(cls, label: str = "default") -> Self:
        instance = cls.full()
        assert isinstance(instance, cls)
        instance.label = label
        instance.cache = {"label": label}
        return instance

    def __getstate__(self) -> str:
        return self.label

    def __setstate__(self, state: str) -> None:
        self.label = state


class PositionalCachedRange(CachedRange):
    def __getnewargs__(self) -> tuple[str]:
        return (self.label,)


class KeywordCachedRange(CachedRange):
    def __new__(cls, *, label: str) -> Self:
        return super().__new__(cls, label)

    def __getnewargs_ex__(self) -> tuple[tuple[()], dict[str, str]]:
        return (), {"label": self.label}




class SetstateRange(VersionRange):
    """Restore the default dictionary and slots, then initialize a cache."""

    label: str
    cache: dict[str, bool]

    def __setstate__(
        self, state: tuple[dict[str, object] | None, dict[str, object]]
    ) -> None:
        attributes, slots = state
        if attributes is not None:
            self.__dict__.update(attributes)
        for name, value in slots.items():
            setattr(self, name, value)
        self.cache = {}




class StaticStateRange(VersionRange):
    label: str

    @staticmethod
    def __getstate__() -> dict[str, str]:
        return {"label": "constraint"}


class ClassStateRange(VersionRange):
    label: str

    @classmethod
    def __getstate__(cls) -> dict[str, str]:
        return {"label": cls.__name__}




class ReducedRange(VersionRange):
    def __reduce__(self) -> str | tuple[Callable[[], VersionRange], tuple[()]]:
        if self.is_empty:
            return "REDUCED_EMPTY_RANGE"
        return type(self).empty, ()


REDUCED_EMPTY_RANGE = ReducedRange.empty()


