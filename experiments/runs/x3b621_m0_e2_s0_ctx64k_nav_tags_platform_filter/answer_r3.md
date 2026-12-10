The implementation is complete. Here's what I changed:

1. **Added `Iterable` import** from `collections.abc` in `src/packaging/utils.py`.

2. **Added `platforms` parameter** to `parse_wheel_filename`:
   - Type: `Iterable[str] | None = None` (keyword-only)
   - When `None`, behavior is unchanged.
   - When a bare `str` is passed, raises `TypeError`.
   - Otherwise, iterates over the provided platform names, normalizes them using `_normalize_string` (replaces `.`, `-`, spaces with `_`) and lowercases them.
   - Checks if any tag's platform is `"any"` (passes for any `platforms`, including empty) or if any tag's normalized platform matches the normalized set.
   - If no match, raises `InvalidWheelFilename`.

3. **Updated docstring** with description of the `platforms` parameter, the `TypeError` raise condition, and a `.. versionadded:: 26.4` directive.