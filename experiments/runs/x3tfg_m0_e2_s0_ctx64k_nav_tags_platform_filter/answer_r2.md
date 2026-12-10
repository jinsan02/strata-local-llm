### EDIT: tests/test_platforms.py
<<<<<<< SEARCH
=======
# This file is dual licensed under the terms of the Apache License, Version
# 2.0, and the BSD License. See the LICENSE file in the root of this repository
# for complete details.

from __future__ import annotations

import pytest

from packaging.tags import Tag
from packaging.utils import (
    InvalidWheelFilename,
    parse_wheel_filename,
)
from packaging.version import Version


class TestParseWheelFilenamePlatforms:
    """Tests for the platforms parameter of parse_wheel_filename."""

    def test_platforms_none_default(self):
        """When platforms is None (default), behavior is unchanged."""
        name, ver, build, tags = parse_wheel_filename("foo-1.0-py3-none-any.whl")
        assert name == "foo"
        assert ver == Version("1.0")
        assert build == ()
        assert tags == frozenset({Tag("py3", "none", "any")})

    def test_platforms_empty_list(self):
        """Empty platforms list rejects wheels without 'any' platform."""
        with pytest.raises(InvalidWheelFilename):
            parse_wheel_filename("foo-1.0-py3-none-linux_x86_64.whl", platforms=[])

    def test_platforms_empty_list_any_platform(self):
        """Empty platforms list accepts wheels with 'any' platform."""
        name, ver, build, tags = parse_wheel_filename(
            "foo-1.0-py3-none-any.whl", platforms=[]
        )
        assert name == "foo"

    def test_platforms_list_match(self):
        """Platforms list with matching platform passes."""
        name, ver, build, tags = parse_wheel_filename(
            "foo-1.0-py3-none-linux_x86_64.whl",
            platforms=["linux_x86_64"],
        )
        assert name == "foo"

    def test_platforms_list_no_match(self):
        """Platforms list with no matching platform raises."""
        with pytest.raises(InvalidWheelFilename):
            parse_wheel_filename(
                "foo-1.0-py3-none-linux_x86_64.whl",
                platforms=["macosx_10_15_x86_64"],
            )

    def test_platforms_tuple_match(self):
        """Platforms as tuple works."""
        name, ver, build, tags = parse_wheel_filename(
            "foo-1.0-py3-none-win_amd64.whl",
            platforms=("win_amd64", "linux_x86_64"),
        )
        assert name == "foo"

    def test_platforms_set_match(self):
        """Platforms as set works."""
        name, ver, build, tags = parse_wheel_filename(
            "foo-1.0-py3-none-win_amd64.whl",
            platforms={"win_amd64", "linux_x86_64"},
        )
        assert name == "foo"

    def test_platforms_generator_match(self):
        """Platforms as generator works."""
        def gen():
            yield "win_amd64"
            yield "linux_x86_64"

        name, ver, build, tags = parse_wheel_filename(
            "foo-1.0-py3-none-win_amd64.whl",
            platforms=gen(),
        )
        assert name == "foo"

    def test_platforms_str_raises_typeerror(self):
        """Passing a single str as platforms raises TypeError."""
        with pytest.raises(TypeError):
            parse_wheel_filename(
                "foo-1.0-py3-none-any.whl",
                platforms="linux_x86_64",
            )

    def test_platforms_normalization_dashes(self):
        """Platform names with dashes are normalized."""
        name, ver, build, tags = parse_wheel_filename(
            "foo-1.0-py3-none-manylinux_2_17_x86_64.whl",
            platforms=["manylinux-2-17-x86_64"],
        )
        assert name == "foo"

    def test_platforms_normalization_dots(self):
        """Platform names with dots are normalized."""
        name, ver, build, tags = parse_wheel_filename(
            "foo-1.0-py3-none-macosx_11_0_arm64.whl",
            platforms=["macosx.11.0.arm64"],
        )
        assert name == "foo"

    def test_platforms_normalization_whitespace(self):
        """Platform names with whitespace are normalized."""
        name, ver, build, tags = parse_wheel_filename(
            "foo-1.0-py3-none-win_amd64.whl",
            platforms=["win amd64"],
        )
        assert name == "foo"

    def test_platforms_normalization_uppercase(self):
        """Platform names are lowercased."""
        name, ver, build, tags = parse_wheel_filename(
            "foo-1.0-py3-none-win_amd64.whl",
            platforms=["WIN_AMD64"],
        )
        assert name == "foo"

    def test_platforms_mixed_normalization(self):
        """Platform names with mixed normalization styles."""
        name, ver, build, tags = parse_wheel_filename(
            "foo-1.0-py3-none-macosx_11_0_arm64.whl",
            platforms=["macOS-11.0-arm64"],
        )
        assert name == "foo"

    def test_platforms_any_tag_matches_any_platforms(self):
        """A wheel with 'any' platform tag passes any platforms filter."""
        name, ver, build, tags = parse_wheel_filename(
            "foo-1.0-py3-none-any.whl",
            platforms=["linux_x86_64", "win_amd64"],
        )
        assert name == "foo"

    def test_platforms_multiple_tags_one_match(self):
        """Wheel with multiple tags passes if any tag matches."""
        name, ver, build, tags = parse_wheel_filename(
            "foo-1.0-py2.py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl",
            platforms=["manylinux2014_x86_64"],
        )
        assert name == "foo"

    def test_platforms_multiple_tags_no_match(self):
        """Wheel with multiple tags fails if no tag matches."""
        with pytest.raises(InvalidWheelFilename):
            parse_wheel_filename(
                "foo-1.0-py2.py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl",
                platforms=["win_amd64"],
            )

    def test_platforms_with_build_number(self):
        """Platforms filter works with build numbers."""
        name, ver, build, tags = parse_wheel_filename(
            "foo-1.0-1000-py3-none-linux_x86_64.whl",
            platforms=["linux_x86_64"],
        )
        assert name == "foo"
        assert build == (1000, "")

    def test_existing_validation_still_works(self):
        """Existing filename validation errors are raised before platforms check."""
        with pytest.raises(InvalidWheelFilename):
            parse_wheel_filename(
                "invalid.whl",
                platforms=["linux_x86_64"],
            )

    def test_platforms_preserves_return_value(self):
        """Return value is unchanged when platforms is used."""
        name, ver, build, tags = parse_wheel_filename(
            "foo-1.0-py3-none-linux_x86_64.whl",
            platforms=["linux_x86_64"],
        )
        assert name == "foo"
        assert ver == Version("1.0")
        assert build == ()
        assert tags == frozenset({Tag("py3", "none", "linux_x86_64")})

    def test_platforms_with_validate_order(self):
        """Platforms works together with validate_order."""
        with pytest.raises(InvalidWheelFilename):
            parse_wheel_filename(
                "foo-1.0-py3.py2-none-any.whl",
                validate_order=True,
                platforms=["any"],
            )

        name, ver, build, tags = parse_wheel_filename(
            "foo-1.0-py3.py2-none-any.whl",
            validate_order=False,
            platforms=["any"],
        )
        assert name == "foo"
>>>>>>> REPLACE

---

### 변경 내용 요약
1. `src/packaging/utils.py`의 `parse_wheel_filename` 함수에 키워드 전용 인자 `platforms: Iterable[str] | None = None`을 추가했습니다.
2. `platforms`가 `None`이 아니면, 문자열을 직접 전달했을 때 `TypeError`를 던지고, 그 외 iterable에서 각 플랫폼 이름을 `.`/`-`/공백을 `_`로 치환하고 소문자로 변환한 정규화 규칙을 적용하여 비교합니다.
3. 태그 중 하나라도 `any`이거나 정규화된 플랫폼 이름과 일치하면 통과하고, 일치하는 태그가 없으면 `InvalidWheelFilename`을 던집니다.
4. 기존 검증 로직(확장자, 이름, 버전, 빌드 번호, 태그 구조)이 먼저 실행되므로 기존 동작과 오류 메시지는 전혀 변경되지 않았습니다.
5. 새로운 동작을 검증하는 `tests/test_platforms.py` 테스트 파일을 생성했습니다.