<tool_call>
<function=edit_file>
<parameter=new_string>
def _get_extra_values(markers: MarkerList) -> set[str]:
    """Extract extra values from marker expressions.

    Only extracts values from ``extra == "value"`` or ``"value" == extra``
    comparisons. Ignores ``in``/``not in`` and other operators.
    """
    extra_values: set[str] = set()

    def _extract(marker: MarkerAtom) -> None:
        if isinstance(marker, list):
            for item in marker:
                _extract(item)
        elif isinstance(marker, tuple):
            if len(marker) == 3:
                lhs, op, rhs = marker
                if op.serialize() in ("==", "!="):
                    if isinstance(lhs, Variable) and lhs.value == "extra":
                        if isinstance(rhs, Value):
                            extra_values.add(rhs.value)
                    elif isinstance(rhs, Variable) and rhs.value == "extra":
                        if isinstance(lhs, Value):
                            extra_values.add(lhs.value)

    for marker in markers:
        _extract(marker)

    return extra_values


class _Validator(Generic[T]):
</parameter>
<parameter=old_string>
class _Validator(Generic[T]):
</parameter>
<parameter=path>
src/packaging/metadata.py
</parameter>
</function>
</tool_call>