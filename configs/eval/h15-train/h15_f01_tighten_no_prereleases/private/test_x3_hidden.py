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













    def test_false_policy_recovers_release_equivalent(self) -> None:
        # ``~(>=3.14)`` is ``(-inf, 3.14)``, whose exclusive final upper admits
        # 3.14's pre-releases at the bounds level. Under ``prereleases=False``
        # those are excluded, so it recovers as the terser release-equivalent
        # ``<3.14``; the recovered set accepts the same releases.
        r = ~vr(">=3.14", prereleases=False)
        recovered = r.to_specifier_set()
        assert recovered is not None
        assert str(recovered) == "<3.14"
        assert r._same_releases(recovered.to_range())
        # None / True keep pre-releases, so the tightening is not equivalent and
        # the exact ``!=3.14,<=3.14`` form stands.
        assert str((~vr(">=3.14")).to_specifier_set()) == "!=3.14,<=3.14"
        true_recovered = (~vr(">=3.14", prereleases=True)).to_specifier_set()
        assert str(true_recovered) == "!=3.14,<=3.14"

    def test_false_policy_no_tightening_when_unbounded_above(self) -> None:
        # ``~(==3.14+local)`` extends to +inf, so its last upper is not a final
        # exclusive bound; nothing is tightened and the exact ``!=`` form stands.
        r = ~vr("==3.14+local", prereleases=False)
        recovered = r.to_specifier_set()
        assert recovered is not None
        assert str(recovered) == "!=3.14+local"
        assert recovered.to_range() == r

    def test_false_policy_disjoint_union_stays_none(self) -> None:
        # A disjoint union under ``prereleases=False`` has no single-set form, the
        # same as under None/True. Tightening only the last (here pre-release dev0)
        # upper avoids snapping the inner ``5)`` into a ``.dev0`` gap, which would
        # otherwise fabricate a long ``!=5.*,...,!=999.*`` chain.
        r = vr("<=5,!=5", prereleases=False) | vr("==1000.*", prereleases=False)
        assert len(r._bounds) == 2
        assert r.to_specifier_set() is None















    @pytest.mark.parametrize("prereleases", [None, True, False])
    def test_dev0_span_roundtrips_every_policy(self, prereleases: bool | None) -> None:
        # The reported regression: a ``.dev0`` lower with a wider-than-one-family
        # span (``>=3.8.dev0,<3.14``) re-encodes under every pre-release policy.
        r = vr(">=3.8.dev0,<3.14", prereleases=prereleases)
        recovered = r.to_specifier_set()
        assert recovered is not None
        assert recovered.to_range() == r
        assert str(recovered) == "<3.14.dev0,>=3.8.dev0"
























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






class TestCoverageEdges:
    """Targeted cases for branches the grid does not reach."""


















    def test_configured_false_lower_keeps_dev0(self) -> None:
        # Under configured False the recovered set keeps the synthetic .dev0 so
        # it matches the range under a prereleases=True override (no stripping).
        r = ~vr("<1.5", prereleases=False)
        recovered = r.to_specifier_set()
        assert recovered is not None
        assert recovered.to_range() == r
        assert r.contains("1.5a1", prereleases=True) == recovered.contains(
            "1.5a1", prereleases=True
        )

    def test_configured_false_upper_keeps_dev0(self) -> None:
        r = ~vr(">1.0.post1", prereleases=False)
        recovered = r.to_specifier_set()
        assert recovered is not None
        assert recovered.to_range() == r







    def test_configured_false_multi_bound_roundtrip(self) -> None:
        r = vr(">=1.5,<3", prereleases=False)
        recovered = r.to_specifier_set()
        assert recovered is not None
        assert recovered.to_range() == r















    def test_configured_false_le_roundtrip(self) -> None:
        r = vr("<=1.0", prereleases=False)
        recovered = r.to_specifier_set()
        assert recovered is not None
        assert recovered.to_range() == r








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


