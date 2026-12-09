### EDIT: src/packaging/markers.py
<<<<<<< SEARCH
from .utils import canonicalize_name
=======
from .utils import NormalizedName, canonicalize_name
>>>>>>> REPLACE

### EDIT: src/packaging/markers.py
<<<<<<< SEARCH
def _evaluate_markers(
    markers: MarkerList, environment: Mapping[str, str | AbstractSet[str]]
=======
def _marker_referenced_extras(
    markers: MarkerList,
) -> frozenset[NormalizedName]:
    """Return all extra names referenced in a marker tree.

    Extracts extra names from:
    - ``extra == "name"`` / ``"name" == extra``
    - ``"name" in extras`` / ``"name" not in extras``

    Only ``extra`` and ``extras`` variables are considered; other variables
    like ``python_version`` are ignored.
    """
    extras: set[NormalizedName] = set()
    for item in markers:
        if isinstance(item, list):
            extras |= _marker_referenced_extras(item)
        elif isinstance(item, tuple):
            lhs, _op, rhs = item
            if isinstance(lhs, Variable) and lhs.value == "extra" and isinstance(rhs, Value):
                extras.add(cast("NormalizedName", rhs.value))
            elif isinstance(rhs, Variable) and rhs.value == "extra" and isinstance(lhs, Value):
                extras.add(cast("NormalizedName", lhs.value))
            elif isinstance(lhs, Value) and isinstance(rhs, Variable) and rhs.value == "extras":
                extras.add(cast("NormalizedName", lhs.value))
            elif isinstance(rhs, Value) and isinstance(lhs, Variable) and lhs.value == "extras":
                extras.add(cast("NormalizedName", rhs.value))
    return frozenset(extras)


def _evaluate_markers(
    markers: MarkerList, environment: Mapping[str, str | AbstractSet[str]]
>>>>>>> REPLACE

### EDIT: src/packaging/markers.py
<<<<<<< SEARCH
    def evaluate_prepared(
        self, environment: Mapping[str, str | AbstractSet[str]]
=======
    def referenced_extras(self) -> frozenset[NormalizedName]:
        """Return all extra names referenced in this marker.

        Extracts extra names from comparisons like ``extra == "x"``,
        ``"x" == extra``, ``"x" in extras``, ``"x" not in extras``, etc.
        Names are returned in their normalized form.
        """
        return _marker_referenced_extras(self._markers)

    def evaluate_prepared(
        self, environment: Mapping[str, str | AbstractSet[str]]
>>>>>>> REPLACE

### EDIT: src/packaging/requirements.py
<<<<<<< SEARCH
    def __replace__(
        self,
=======
    @property
    def marker_extras(self) -> frozenset[str]:
        """Return all extra names referenced in the requirement's marker.

        If the requirement has no marker, returns an empty frozenset.
        """
        if self.marker is None:
            return frozenset()
        return self.marker.referenced_extras()

    def __replace__(
        self,
>>>>>>> REPLACE