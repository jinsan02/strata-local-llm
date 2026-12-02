### EDIT: src/packaging/metadata.py
<<<<<<< SEARCH
class Metadata:
=======
def _extract_extras_from_marker(marker: list) -> set[utils.NormalizedName]:
    """Extract normalized extra names from a marker tree."""
    extras: set[utils.NormalizedName] = set()
    if isinstance(marker, list):
        for item in marker:
            extras |= _extract_extras_from_marker(item)
    elif isinstance(marker, tuple):
        # MarkerItem: (lhs, op, rhs)
        lhs, op, rhs = marker
        if op.serialize() == "==":
            # Check for extra == "value" or "value" == extra
            if isinstance(lhs, Variable) and lhs.value == "extra" and isinstance(rhs, Value):
                extras.add(utils.canonicalize_name(rhs.value))
            elif isinstance(rhs, Variable) and rhs.value == "extra" and isinstance(lhs, Value):
                extras.add(utils.canonicalize_name(lhs.value))
    return extras


class Metadata:
>>>>>>> REPLACE