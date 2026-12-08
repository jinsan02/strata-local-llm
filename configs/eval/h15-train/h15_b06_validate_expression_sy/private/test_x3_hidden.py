import pytest

from packaging.licenses import (
    InvalidLicenseExpression,
    canonicalize_license_expression,
)
from packaging.licenses._spdx import EXCEPTIONS, LICENSES








@pytest.mark.parametrize("depth", [201, 1000])
@pytest.mark.parametrize("license_expression", ["MIT", "MIT AND Apache-2.0"])
def test_license_parentheses_exceed_nesting_limit(
    depth: int, license_expression: str
) -> None:
    expression = "(" * depth + license_expression + ")" * depth
    with pytest.raises(InvalidLicenseExpression) as exc_info:
        canonicalize_license_expression(expression)

    assert str(exc_info.value) == f"Invalid license expression: {expression!r}"
















