<tool_call>
<function=edit_file>
<parameter=path>
src/packaging/metadata.py
</parameter>
<parameter=old_string>
from __future__ import annotations

__lazy_modules__ = {
    "email.header",
    "email.parser",
    "keyword",
    "pathlib",
    f"{__spec__.parent}",
    f"{__spec__.parent}.errors",
}

import email.header
import email.message
import email.parser
import email.policy
import keyword
import pathlib
import re
import typing
from typing import (
    Any,
    Generic,
    Literal,
    TypedDict,
    cast,
)

from . import licenses, requirements, specifiers, utils
from . import version as version_module
from .errors import ExceptionGroup, _ErrorCollector

if typing.TYPE_CHECKING:
    from collections.abc import Callable

    from .licenses import NormalizedLicenseExpression
    from .version import Version

T = typing.TypeVar("T")
</parameter>
<parameter=new_string>
from __future__ import annotations

__lazy_modules__ = {
    "email.header",
    "email.parser",
    "keyword",
    "pathlib",
    f"{__spec__.parent}",
    f"{__spec__.parent}.errors",
    f"{__spec__.parent}._parser",
}

import email.header
import email.message
import email.parser
import email.policy
import keyword
import pathlib
import re
import typing
from typing import (
    Any,
    Generic,
    Literal,
    TypedDict,
    cast,
)

from . import licenses, requirements, specifiers, utils
from . import version as version_module
from ._parser import MarkerAtom, MarkerLogical, Value, Variable
from .errors import ExceptionGroup, _ErrorCollector

if typing.TYPE_CHECKING:
    from collections.abc import Callable

    from .licenses import NormalizedLicenseExpression
    from .version import Version

T = typing.TypeVar("T")
</parameter>
</function>
</tool_call>