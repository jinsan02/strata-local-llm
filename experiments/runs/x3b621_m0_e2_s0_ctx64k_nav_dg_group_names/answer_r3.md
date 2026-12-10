The changes are complete. Here's a summary of what was modified in `src/packaging/dependency_groups.py`:

1. **Imported** `_validate_regex` from `.utils` — the same regex used for core metadata `Name` field validation.

2. **Added `InvalidGroupName`** — a new exception class (`ValueError` subclass) in the error types section, and added it to `__all__`.

3. **Added `_validate_group_name(name)` helper** — validates the name against `_validate_regex` and raises `InvalidGroupName(f"Invalid dependency group name: {name!r}")` if invalid. Returns the normalized name on success.

4. **Modified `_normalize_group_names()`** — now catches `InvalidGroupName` for each invalid group name key and reports them via the existing `_ErrorCollector`, so they're batched together with other errors (like duplicates).

5. **Modified `lookup()` and `resolve()`** — both now call `_validate_group_name()` instead of `_normalize_name()`, so they raise `InvalidGroupName` immediately as a single exception before any other processing.