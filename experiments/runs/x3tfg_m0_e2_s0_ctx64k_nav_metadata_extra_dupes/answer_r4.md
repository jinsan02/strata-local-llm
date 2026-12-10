### EDIT: src/packaging/metadata.py
<<<<<<< SEARCH
from . import licenses, requirements, specifiers, utils
=======
from . import licenses, markers, requirements, specifiers, utils
>>>>>>> REPLACE

### EDIT: src/packaging/metadata.py
<<<<<<< SEARCH
    return cast("RawMetadata", raw), unparsed


# Keep the two values in sync.
=======
    return cast("RawMetadata", raw), unparsed


def _get_extra_values_from_markers(markers_list: list) -> set[str]:
    extras = set()
    for item in markers_list:
        if isinstance(item, list):
            extras.update(_get_extra_values_from_markers(item))
        elif isinstance(item, tuple) and len(item) == 3:
            lhs, op, rhs = item
            op_str = op.serialize()
            if op_str in ("==", "!="):
                if isinstance(lhs, markers.Variable) and lhs.value == "extra":
                    if isinstance(rhs, markers.Value):
                        extras.add(rhs.value)
                elif isinstance(rhs, markers.Variable) and rhs.value == "extra":
                    if isinstance(lhs, markers.Value):
                        extras.add(lhs.value)
    return extras


# Keep the two values in sync.
>>>>>>> REPLACE

### EDIT: src/packaging/metadata.py
<<<<<<< SEARCH
    def _process_provides_extra(
        self,
        value: list[str],
    ) -> list[utils.NormalizedName]:
        normalized_names = []
        try:
            for name in value:
                normalized_names.append(utils.canonicalize_name(name, validate=True))
        except utils.InvalidName as exc:
            raise self._invalid_metadata(
                f"{name!r} is invalid for {self.raw_name!r}", cause=exc
            ) from exc
        else:
            return normalized_names
=======
    def _process_provides_extra(
        self,
        value: list[str],
    ) -> list[utils.NormalizedName]:
        normalized_names = []
        for name in value:
            try:
                normalized = utils.canonicalize_name(name, validate=True)
            except utils.InvalidName as exc:
                raise self._invalid_metadata(
                    f"{name!r} is invalid for {self.raw_name!r}", cause=exc
                ) from exc
            if normalized in normalized_names:
                raise self._invalid_metadata(
                    f"duplicate provides-extra: {normalized!r}"
                )
            normalized_names.append(normalized)
        return normalized_names
>>>>>>> REPLACE

### EDIT: src/packaging/metadata.py
<<<<<<< SEARCH
                except InvalidMetadata as exc:
                    collector.error(exc)

            collector.finalize("invalid metadata")
=======
                except InvalidMetadata as exc:
                    collector.error(exc)

            # Check for undeclared extras
            try:
                provided_extras_raw = ins._raw.get("provides_extra")
                if provided_extras_raw is not None:
                    provided_extras_normalized = ins.provides_extra
                    requires_dist = ins.requires_dist
                    if requires_dist is not None:
                        for req in requires_dist:
                            if req.marker:
                                extra_names = _get_extra_values_from_markers(req.marker._markers)
                                for extra_name in extra_names:
                                    if extra_name not in provided_extras_normalized:
                                        collector.error(
                                            InvalidMetadata(
                                                "requires-dist",
                                                f"extra {extra_name!r} is not defined in provides_extra"
                                            )
                                        )
            except InvalidMetadata:
                pass

            collector.finalize("invalid metadata")
>>>>>>> REPLACE