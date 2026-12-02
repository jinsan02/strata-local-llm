### EDIT: src/packaging/metadata.py
<<<<<<< SEARCH
_REQUIRED_ATTRS = frozenset(["metadata_version", "name", "version"])


class _Validator(Generic[T]):
=======
_REQUIRED_ATTRS = frozenset(["metadata_version", "name", "version"])


def _extract_extra_values_from_marker(marker: markers.MarkerList) -> set[str]:
    """Extract extra values from marker comparisons."""
    extras: set[str] = set()

    def _recurse(node: markers.MarkerAtom | markers.MarkerLogical) -> None:
        if isinstance(node, list):
            for item in node:
                _recurse(item)
        elif isinstance(node, tuple):
            lhs, _op, rhs = node
            if isinstance(lhs, markers.Variable) and lhs.value == "extra" and isinstance(rhs, markers.Value):
                extras.add(rhs.value)
            elif isinstance(rhs, markers.Variable) and rhs.value == "extra" and isinstance(lhs, markers.Value):
                extras.add(lhs.value)

    _recurse(marker)
    return extras


class _Validator(Generic[T]):
>>>>>>> REPLACE

### EDIT: src/packaging/metadata.py
<<<<<<< SEARCH
                    collector.error(exc)

            collector.finalize("invalid metadata")
=======
                    collector.error(exc)

            # Check for undeclared extras in requires_dist markers
            try:
                provides_extra = ins.provides_extra
                requires_dist = ins.requires_dist
            except InvalidMetadata:
                pass
            else:
                if provides_extra is not None and requires_dist is not None:
                    for req in requires_dist:
                        if req.marker is not None:
                            for ev in _extract_extra_values_from_marker(req.marker._markers):
                                if utils.canonicalize_name(ev) not in provides_extra:
                                    collector.error(
                                        InvalidMetadata(
                                            "requires-dist",
                                            f"extra {ev!r} in marker is not in provides-extra",
                                        )
                                    )

            collector.finalize("invalid metadata")
>>>>>>> REPLACE