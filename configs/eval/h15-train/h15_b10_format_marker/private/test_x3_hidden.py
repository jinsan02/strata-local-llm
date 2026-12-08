# This file is dual licensed under the terms of the Apache License, Version
# 2.0, and the BSD License. See the LICENSE file in the root of this repository
# for complete details.

from __future__ import annotations

import functools
import itertools
import operator
import os
import pickle
import platform
import sys
from types import MappingProxyType
from typing import TYPE_CHECKING, Any, NamedTuple, cast
from unittest import mock

import pytest

import packaging.markers
from packaging._parser import (
    _MAX_MARKER_NESTING,
    Node,
    Op,
    Value,
    Variable,
    process_python_str,
)
from packaging.markers import (
    EvaluateContext,
    InvalidMarker,
    Marker,
    UndefinedComparison,
    UndefinedEnvironmentName,
    _cached_default_environment,
    _format_full_version,
    default_environment,
    prepare_environment,
)
from packaging.utils import canonicalize_name

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Set as AbstractSet

VARIABLES = [
    "extra",
    "implementation_name",
    "implementation_version",
    "os_name",
    "platform_machine",
    "platform_release",
    "platform_system",
    "platform_version",
    "python_full_version",
    "python_version",
    "platform_python_implementation",
    "sys_platform",
]

PEP_345_VARIABLES = [
    "os.name",
    "sys.platform",
    "platform.version",
    "platform.machine",
    "platform.python_implementation",
]

SETUPTOOLS_VARIABLES = ["python_implementation"]

OPERATORS = ["===", "==", ">=", "<=", "!=", "~=", ">", "<", "in", "not in"]

VALUES = [
    "1.0",
    "5.6a0",
    "dog",
    "freebsd",
    "literally any string can go here",
    "things @#4 dsfd (((",
]






class FakeVersionInfo(NamedTuple):
    major: int
    minor: int
    micro: int
    releaselevel: str
    serial: int




class TestMarker:

    @pytest.mark.parametrize("padding", ["", " ", "\t", " \t "])
    @pytest.mark.parametrize("nested", [False, True])
    def test_marker_atom_whitespace(self, padding: str, nested: bool) -> None:
        text = f'{padding}os_name{padding}=={padding}"posix"{padding}'
        if nested:
            text = f"{padding}({text}){padding}"
        marker = Marker(text)
        assert str(marker) == 'os_name == "posix"'
        assert marker.evaluate({"os_name": "posix"})




    def test_parses_nesting_at_limit(self) -> None:
        depth = _MAX_MARKER_NESTING
        marker = Marker("(" * depth + 'python_version >= "3"' + ")" * depth)
        assert marker == Marker('python_version >= "3"')






    @pytest.mark.parametrize(
        ("marker_string", "expected"),
        [
            # Test the different quoting rules
            ("python_version == '2.7'", 'python_version == "2.7"'),
            ('python_version == "2.7"', 'python_version == "2.7"'),
            (
                '\'a" == os_name or python_version >= "0" or "b\' == os_name',
                '\'a" == os_name or python_version >= "0" or "b\' == os_name',
            ),
            # Test and/or expressions
            (
                'python_version == "2.7" and os_name == "linux"',
                'python_version == "2.7" and os_name == "linux"',
            ),
            (
                'python_version == "2.7" or os_name == "linux"',
                'python_version == "2.7" or os_name == "linux"',
            ),
            (
                'python_version == "2.7" and os_name == "linux" or '
                'sys_platform == "win32"',
                'python_version == "2.7" and os_name == "linux" or '
                'sys_platform == "win32"',
            ),
            # Test nested expressions and grouping with ()
            ('(python_version == "2.7")', 'python_version == "2.7"'),
            (
                '(python_version == "2.7" and sys_platform == "win32")',
                'python_version == "2.7" and sys_platform == "win32"',
            ),
            (
                'python_version == "2.7" and (sys_platform == "win32" or '
                'sys_platform == "linux")',
                'python_version == "2.7" and (sys_platform == "win32" or '
                'sys_platform == "linux")',
            ),
        ],
    )
    def test_str_repr_eq_hash(self, marker_string: str, expected: str) -> None:
        m = Marker(marker_string)
        assert str(m) == expected
        assert repr(m) == f"<Marker({str(m)!r})>"
        # Objects created from the same string should be equal.
        assert m == Marker(marker_string)
        # Objects created from the equivalent strings should also be equal.
        assert m == Marker(expected)
        # Objects created from the same string should have the same hash.
        assert hash(Marker(marker_string)) == hash(Marker(marker_string))
        # Objects created from equivalent strings should also have the same hash.
        assert hash(Marker(marker_string)) == hash(Marker(expected))

































































# Pickle bytes generated with packaging==26.1, Python 3.13.1, pickle protocol 2.
# Format: __slots__ (no __getstate__), state is (None, {slot: value}).
_PACKAGING_26_1_PICKLE_MARKER_PYTHON_VERSION_GE_3_8 = (
    b"\x80\x02cpackaging.markers\nMarker\nq\x00)\x81q\x01N}q\x02X\x08\x00"
    b"\x00\x00_markersq\x03]q\x04cpackaging._parser\nVariable\nq\x05)\x81"
    b"q\x06N}q\x07X\x05\x00\x00\x00valueq\x08X\x0e\x00\x00\x00python_vers"
    b"ionq\ts\x86q\nbcpackaging._parser\nOp\nq\x0b)\x81q\x0cN}q\rh\x08X\x02"
    b"\x00\x00\x00>=q\x0es\x86q\x0fbcpackaging._parser\nValue\nq\x10)\x81q"
    b"\x11N}q\x12h\x08X\x03\x00\x00\x003.8q\x13s\x86q\x14b\x87q\x15as\x86"
    b"q\x16b."
)


# Pickle bytes generated with packaging==26.0, Python 3.13.1, pickle protocol 2.
# Format: __slots__ (no __getstate__), state is plain __dict__.
_PACKAGING_26_0_PICKLE_MARKER_PYTHON_VERSION_GE_3_8 = (
    b"\x80\x02cpackaging.markers\nMarker\nq\x00)\x81q\x01}q\x02X\x08\x00\x00"
    b"\x00_markersq\x03]q\x04cpackaging._parser\nVariable\nq\x05)\x81q\x06N}"
    b"q\x07X\x05\x00\x00\x00valueq\x08X\x0e\x00\x00\x00python_versionq\ts\x86"
    b"q\nbcpackaging._parser\nOp\nq\x0b)\x81q\x0cN}q\rh\x08X\x02\x00\x00"
    b"\x00>=q\x0es\x86q\x0fbcpackaging._parser\nValue\nq\x10)\x81q\x11N}q\x12"
    b"h\x08X\x03\x00\x00\x003.8q\x13s\x86q\x14b\x87q\x15asb."
)

# Format: __slots__ with Node objects using __dict__ format (packaging <= 25.0).
# Now loadable because Node classes have __getstate__/__setstate__.
_PACKAGING_25_0_PICKLE_MARKER_PYTHON_VERSION_GE_3_8 = (
    b"\x80\x02cpackaging.markers\nMarker\nq\x00)\x81q\x01}q\x02X\x08\x00\x00"
    b"\x00_markersq\x03]q\x04cpackaging._parser\nVariable\nq\x05)\x81q\x06}q\x07"
    b"X\x05\x00\x00\x00valueq\x08X\x0e\x00\x00\x00python_versionq\tsbcpackaging"
    b"._parser\nOp\nq\n)\x81q\x0b}q\x0ch\x08X\x02\x00\x00\x00>=q\rsbcpackaging"
    b"._parser\nValue\nq\x0e)\x81q\x0f}q\x10h\x08X\x03\x00\x00\x003.8q\x11sb\x87"
    b"q\x12asb."
)


















Outcome = bool | type[Exception]

PREPARED_EVALUATIONS: list[
    tuple[str, dict[str, Any] | None, EvaluateContext, Outcome]
] = [
    ("os_name == 'posix'", {"os_name": "posix"}, "metadata", True),
    ("os_name == 'posix'", {"os_name": "nt"}, "requirement", False),
    ("os_name == 'posix'", {"os_name": "posix", "nonsense": "kept"}, "lock_file", True),
    ('extra == "fancy-feature"', {"extra": "Fancy.Feature"}, "metadata", True),
    ('extra == "fancy-feature"', {"extra": "fancy-feature"}, "metadata", True),
    ('extra == "fancy-feature"', {"extra": ""}, "metadata", False),
    (
        'extra == "fancy-feature"',
        {"extra": None},
        "metadata",
        False,
    ),
    ('extra == "fancy-feature"', None, "metadata", False),
    ('extra == "fancy-feature"', None, "requirement", UndefinedEnvironmentName),
    ('extra == "fancy-feature"', None, "lock_file", UndefinedEnvironmentName),
    ('"fancy-feature" in extras', None, "lock_file", False),
    (
        '"fancy-feature" in extras',
        {"extras": frozenset({"fancy-feature"})},
        "lock_file",
        True,
    ),
    ('"fancy-feature" in extras', None, "metadata", UndefinedEnvironmentName),
    ('"dev" in dependency_groups', None, "lock_file", False),
    ("extras == 'fancy-feature'", None, "lock_file", UndefinedComparison),
    (
        "python_full_version >= '3'",
        {"python_full_version": "3.11.1+"},
        "metadata",
        True,
    ),
    (
        "python_version >= '3' and sys_platform == 'linux'",
        {"sys_platform": "linux"},
        "metadata",
        True,
    ),
]


def outcome(evaluate: Callable[[], bool]) -> Outcome:
    """Run evaluate, returning its result or the class of the error it raised."""
    try:
        return evaluate()
    except (UndefinedComparison, UndefinedEnvironmentName) as exc:
        return type(exc)






