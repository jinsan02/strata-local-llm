from __future__ import annotations

import copy
import datetime
import pickle
import sys
from pathlib import Path
from typing import Any

import pytest
import tomli_w

from packaging.markers import Marker
from packaging.pylock import (
    Package,
    PackageDirectory,
    PackageSdist,
    PackageVcs,
    PackageWheel,
    Pylock,
    PylockUnsupportedVersionError,
    PylockValidationError,
    is_valid_pylock_path,
)
from packaging.specifiers import SpecifierSet
from packaging.utils import NormalizedName
from packaging.version import Version

from .test_direct_url import _dict_state

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib










































































def test_is_direct() -> None:
    direct_package = Package(
        name=NormalizedName("example"),
        directory=PackageDirectory(path="."),
    )
    assert direct_package.is_direct
    wheel_package = Package(
        name=NormalizedName("example"),
        wheels=[
            PackageWheel(
                url="https://example.com/example-1.0-py3-none-any.whl",
                hashes={"sha256": "f" * 40},
            )
        ],
    )
    assert not wheel_package.is_direct










def _pickle_example() -> Pylock:
    hashes = {"sha256": "f" * 40}
    return Pylock.from_dict(
        {
            "lock-version": "1.0",
            "created-by": "pip",
            "environments": ["os_name == 'posix'"],
            "requires-python": ">=3.10",
            "packages": [
                {
                    "name": "a",
                    "version": "1.0",
                    "sdist": {"url": "https://e.com/a-1.0.tar.gz", "hashes": hashes},
                    "wheels": [
                        {
                            "url": "https://e.com/a-1.0-py3-none-any.whl",
                            "hashes": hashes,
                        }
                    ],
                },
                {
                    "name": "b",
                    "vcs": {
                        "type": "git",
                        "url": "https://g.c/b.git",
                        "commit-id": "a" * 40,
                    },
                },
                {"name": "c", "directory": {"path": "c", "editable": True}},
                {
                    "name": "d",
                    "archive": {"url": "https://e.com/d.zip", "hashes": hashes},
                },
            ],
            "tool": {"x": {"y": 1}},
        }
    )




