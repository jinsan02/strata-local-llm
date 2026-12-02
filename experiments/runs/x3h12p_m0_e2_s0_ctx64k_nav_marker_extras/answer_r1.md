The implementation is complete. Here's a summary of what was changed:

1. **`src/packaging/markers.py`**:
   - Added `NormalizedName` to the import from `.utils`
   - Added `Marker.referenced_extras()` method that recursively walks the marker tree (`_markers`) and collects all extra names from:
     - `extra == "x"` / `extra != "x"` / `extra <op> "x"` comparisons (where `extra` is the left-hand Variable)
     - `"x" == extra` / `"x" != extra` / `"x" <op> extra` comparisons (where `extra` is the right-hand Variable)
     - `"x" in extras` / `"x" not in extras` membership tests (where `extras` is the right-hand Variable)
   - Added a static helper `_collect_extras()` for the recursive traversal
   - All collected names are passed through `canonicalize_name()` and returned as a `frozenset[NormalizedName]`

2. **`src/packaging/requirements.py`**:
   - Added `NormalizedName` to the import from `.utils`
   - Added `Requirement.marker_extras` property that returns `self.marker.referenced_extras()` if a marker exists, otherwise an empty `frozenset()`