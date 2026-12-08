### EDIT: tests/test_t3_version_properties.py
<<<<<<< SEARCH
# This file is dual licensed under the terms of the Apache License, Version
# 2.0, and the BSD License. See the LICENSE file in the root of this repository
# for complete details.
"""Tests for Version properties: public, base_version, local,
is_prerelease, is_postrelease, is_devrelease, major, minor, micro.

These tests pin the current behaviour; a regression will make them fail.
"""
from __future__ import annotations

import subprocess
import sys

result = subprocess.run(
    [sys.executable, "-m", "pytest", "tests/test_t3_version_properties.py", "-v"],
    capture_output=True, text=True
)
print(result.stdout)
print(result.stderr, file=sys.stderr)
sys.exit(result.returncode)
=======
# This file is dual licensed under the terms of the Apache License, Version
# 2.0, and the BSD License. See the LICENSE file in the root of this repository
# for complete details.
"""Tests for Version properties: public, base_version, local,
is_prerelease, is_postrelease, is_devrelease, major, minor, micro.

These tests pin the current behaviour; a regression will make them fail.
"""
from __future__ import annotations

import pytest

from packaging.version import Version


# ---------------------------------------------------------------------------
# public
# ---------------------------------------------------------------------------


class TestVersionPublic:
    """public  = str(self) with everything after '+' stripped."""

    def test_plain(self) -> None:
        assert Version("1.0.0").public == "1.0.0"

    def test_with_epoch(self) -> None:
        assert Version("1!1.0.0").public == "1!1.0.0"

    def test_with_local(self) -> None:
        assert Version("1.0.0+local").public == "1.0.0"

    def test_with_epoch_and_local(self) -> None:
        assert Version("1!1.0.0+local").public == "1!1.0.0"

    def test_with_pre_and_local(self) -> None:
        assert Version("1.0.0a1+local").public == "1.0.0a1"

    def test_with_post_and_local(self) -> None:
        assert Version("1.0.0.post1+local").public == "1.0.0.post1"

    def test_with_dev_and_local(self) -> None:
        assert Version("1.0.0.dev1+local").public == "1.0.0.dev1"

    def test_with_epoch_pre_post_dev_local(self) -> None:
        assert Version("1!1.0.0a1.post1.dev2+local").public == "1!1.0.0a1.post1.dev2"


# ---------------------------------------------------------------------------
# base_version
# ---------------------------------------------------------------------------


class TestVersionBaseVersion:
    """base_version  = epoch!release with pre/post/dev/local stripped."""

    def test_plain(self) -> None:
        assert Version("1.0.0").base_version == "1.0.0"

    def test_with_local(self) -> None:
        assert Version("1.0.0+local").base_version == "1.0.0"

    def test_with_pre(self) -> None:
        assert Version("1.0.0a1").base_version == "1.0.0"

    def test_with_post(self) -> None:
        assert Version("1.0.0.post1").base_version == "1.0.0"

    def test_with_dev(self) -> None:
        assert Version("1.0.0.dev1").base_version == "1.0.0"

    def test_with_epoch(self) -> None:
        assert Version("1!1.0.0").base_version == "1!1.0.0"

    def test_with_epoch_and_local(self) -> None:
        assert Version("1!1.0.0+local").base_version == "1!1.0.0"

    def test_with_epoch_and_pre(self) -> None:
        assert Version("1!1.0.0a1").base_version == "1!1.0.0"

    def test_with_epoch_and_post(self) -> None:
        assert Version("1!1.0.0.post1").base_version == "1!1.0.0"

    def test_with_epoch_and_dev(self) -> None:
        assert Version("1!1.0.0.dev1").base_version == "1!1.0.0"

    def test_all_parts(self) -> None:
        assert Version("1!1.2.3a1.post2.dev3+local").base_version == "1!1.2.3"

    def test_post0(self) -> None:
        assert Version("1.0.0.post0").base_version == "1.0.0"

    def test_dev0(self) -> None:
        assert Version("1.0.0.dev0").base_version == "1.0.0"


# ---------------------------------------------------------------------------
# local
# ---------------------------------------------------------------------------


class TestVersionLocal:
    """local  = the local segment as a dotted string, or None."""

    def test_none(self) -> None:
        assert Version("1.0.0").local is None

    def test_simple(self) -> None:
        assert Version("1.0.0+abc").local == "abc"

    def test_with_dots(self) -> None:
        assert Version("1.0.0+abc.1.def").local == "abc.1.def"

    def test_with_numbers(self) -> None:
        assert Version("1.0.0+1.2.3").local == "1.2.3"

    def test_with_epoch(self) -> None:
        assert Version("1!1.0.0+abc").local == "abc"

    def test_with_pre(self) -> None:
        assert Version("1.0.0a1+local").local == "local"

    def test_with_post(self) -> None:
        assert Version("1.0.0.post1+local").local == "local"

    def test_with_dev(self) -> None:
        assert Version("1.0.0.dev1+local").local == "local"

    def test_mixed(self) -> None:
        assert Version("1.0.0+abc.1.def.2").local == "abc.1.def.2"


# ---------------------------------------------------------------------------
# is_prerelease
# ---------------------------------------------------------------------------


class TestVersionIsPrerelease:
    """is_prerelease  = True when _pre or _dev is not None."""

    def test_stable(self) -> None:
        assert Version("1.0.0").is_prerelease is False

    def test_alpha(self) -> None:
        assert Version("1.0.0a1").is_prerelease is True

    def test_beta(self) -> None:
        assert Version("1.0.0b1").is_prerelease is True

    def test_rc(self) -> None:
        assert Version("1.0.0rc1").is_prerelease is True

    def test_dev(self) -> None:
        assert Version("1.0.0.dev1").is_prerelease is True

    def test_dev0(self) -> None:
        assert Version("1.0.0.dev0").is_prerelease is True

    def test_post(self) -> None:
        assert Version("1.0.0.post1").is_prerelease is False

    def test_post0(self) -> None:
        assert Version("1.0.0.post0").is_prerelease is False

    def test_local_only(self) -> None:
        assert Version("1.0.0+local").is_prerelease is False

    def test_pre_and_local(self) -> None:
        assert Version("1.0.0a1+local").is_prerelease is True

    def test_dev_and_local(self) -> None:
        assert Version("1.0.0.dev1+local").is_prerelease is True

    def test_post_and_dev(self) -> None:
        # _pre is None but _dev is not None → True
        assert Version("1.0.0.post1.dev1").is_prerelease is True

    def test_pre_and_post(self) -> None:
        assert Version("1.0.0a1.post1").is_prerelease is True

    def test_epoch_dev(self) -> None:
        assert Version("1!1.0.0.dev1").is_prerelease is True

    def test_epoch_pre(self) -> None:
        assert Version("1!1.0.0a1").is_prerelease is True


# ---------------------------------------------------------------------------
# is_postrelease
# ---------------------------------------------------------------------------


class TestVersionIsPostrelease:
    """is_postrelease  = True when _post is not None."""

    def test_stable(self) -> None:
        assert Version("1.0.0").is_postrelease is False

    def test_post(self) -> None:
        assert Version("1.0.0.post1").is_postrelease is True

    def test_post0(self) -> None:
        assert Version("1.0.0.post0").is_postrelease is True

    def test_pre(self) -> None:
        assert Version("1.0.0a1").is_postrelease is False

    def test_dev(self) -> None:
        assert Version("1.0.0.dev1").is_postrelease is False

    def test_local_only(self) -> None:
        assert Version("1.0.0+local").is_postrelease is False

    def test_post_and_local(self) -> None:
        assert Version("1.0.0.post1+local").is_postrelease is True

    def test_pre_and_post(self) -> None:
        assert Version("1.0.0a1.post1").is_postrelease is True

    def test_dev_and_post(self) -> None:
        assert Version("1.0.0.dev1.post1").is_postrelease is True

    def test_epoch_post(self) -> None:
        assert Version("1!1.0.0.post1").is_postrelease is True


# ---------------------------------------------------------------------------
# is_devrelease
# ---------------------------------------------------------------------------


class TestVersionIsDevrelease:
    """is_devrelease  = True when _dev is not None."""

    def test_stable(self) -> None:
        assert Version("1.0.0").is_devrelease is False

    def test_dev(self) -> None:
        assert Version("1.0.0.dev1").is_devrelease is True

    def test_dev0(self) -> None:
        assert Version("1.0.0.dev0").is_devrelease is True

    def test_pre(self) -> None:
        assert Version("1.0.0a1").is_devrelease is False

    def test_post(self) -> None:
        assert Version("1.0.0.post1").is_devrelease is False

    def test_local_only(self) -> None:
        assert Version("1.0.0+local").is_devrelease is False

    def test_dev_and_local(self) -> None:
        assert Version("1.0.0.dev1+local").is_devrelease is True

    def test_pre_and_dev(self) -> None:
        assert Version("1.0.0a1.dev1").is_devrelease is True

    def test_post_and_dev(self) -> None:
        assert Version("1.0.0.post1.dev1").is_devrelease is True

    def test_epoch_dev(self) -> None:
        assert Version("1!1.0.0.dev1").is_devrelease is True


# ---------------------------------------------------------------------------
# major / minor / micro
# ---------------------------------------------------------------------------


class TestVersionMajor:
    """major  = release[0] or 0 if unavailable."""

    def test_three_parts(self) -> None:
        assert Version("1.2.3").major == 1

    def test_two_parts(self) -> None:
        assert Version("1.2").major == 1

    def test_one_part(self) -> None:
        assert Version("1").major == 1

    def test_with_epoch(self) -> None:
        assert Version("1!2.0.0").major == 2

    def test_zero(self) -> None:
        assert Version("0.0.1").major == 0

    def test_with_pre(self) -> None:
        assert Version("1.0.0a1").major == 1

    def test_with_post(self) -> None:
        assert Version("1.0.0.post1").major == 1

    def test_with_dev(self) -> None:
        assert Version("1.0.0.dev1").major == 1

    def test_with_local(self) -> None:
        assert Version("1.0.0+local").major == 1

    def test_many_parts(self) -> None:
        assert Version("1.2.3.4.5").major == 1


class TestVersionMinor:
    """minor  = release[1] or 0 if unavailable."""

    def test_three_parts(self) -> None:
        assert Version("1.2.3").minor == 2

    def test_two_parts(self) -> None:
        assert Version("1.2").minor == 2

    def test_one_part(self) -> None:
        assert Version("1").minor == 0

    def test_with_epoch(self) -> None:
        assert Version("1!1.3.0").minor == 3

    def test_zero(self) -> None:
        assert Version("1.0.0").minor == 0

    def test_with_pre(self) -> None:
        assert Version("1.0.0a1").minor == 0

    def test_with_post(self) -> None:
        assert Version("1.0.0.post1").minor == 0

    def test_with_dev(self) -> None:
        assert Version("1.0.0.dev1").minor == 0

    def test_with_local(self) -> None:
        assert Version("1.0.0+local").minor == 0

    def test_many_parts(self) -> None:
        assert Version("1.2.3.4.5").minor == 2


class TestVersionMicro:
    """micro  = release[2] or 0 if unavailable."""

    def test_three_parts(self) -> None:
        assert Version("1.2.3").micro == 3

    def test_two_parts(self) -> None:
        assert Version("1.2").micro == 0

    def test_one_part(self) -> None:
        assert Version("1").micro == 0

    def test_with_epoch(self) -> None:
        assert Version("1!1.2.4").micro == 4

    def test_zero(self) -> None:
        assert Version("1.2.0").micro == 0

    def test_with_pre(self) -> None:
        assert Version("1.0.0a1").micro == 0

    def test_with_post(self) -> None:
        assert Version("1.0.0.post1").micro == 0

    def test_with_dev(self) -> None:
        assert Version("1.0.0.dev1").micro == 0

    def test_with_local(self) -> None:
        assert Version("1.0.0+local").micro == 0

    def test_many_parts(self) -> None:
        assert Version("1.2.3.4.5").micro == 3
>>>>>>> REPLACE