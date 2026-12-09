### EDIT: src/packaging/metadata.py
<<<<<<< SEARCH
T = typing.TypeVar("T")


__all__ = [
=======
T = typing.TypeVar("T")


def _get_extra_names_from_marker(marker_list: list[Any]) -> set[str]:
    """Extract extra names from a marker list."""
    extras: set[str] = set()
    for item in marker_list:
        if isinstance(item, str):
            continue
        if isinstance(item, tuple):
            lhs, op, rhs = item
            if isinstance(lhs, Variable) and lhs.value == "extra" and isinstance(rhs, Value):
                extras.add(rhs.value)
            elif isinstance(rhs, Variable) and rhs.value == "extra" and isinstance(lhs, Value):
                extras.add(lhs.value)
        else:
            extras.update(_get_extra_names_from_marker(item))
    return extras


__all__ = [
>>>>>>> REPLACE

### EDIT: src/packaging/metadata.py
<<<<<<< SEARCH
            for key in fields_to_check:
                try:
                    if metadata_version:
                        # Can't use getattr() as that triggers descriptor protocol which
                        # will fail due to no value for the instance argument.
                        try:
                            field_metadata_version = Metadata.__dict__[key].added
                        except KeyError:
                            exc = InvalidMetadata(key, f"unrecognized field: {key!r}")
                            collector.error(exc)
                            continue
                        field_age = _VALID_METADATA_VERSIONS.index(
                            field_metadata_version
                        )
                        if field_age > metadata_age:
                            field = _RAW_TO_EMAIL_MAPPING[key]
                            exc = InvalidMetadata(
                                field,
                                f"{field} introduced in metadata version "
                                f"{field_metadata_version}, not {metadata_version}",
                            )
                            collector.error(exc)
                            continue
                    getattr(ins, key)
                except InvalidMetadata as exc:
                    collector.error(exc)

            collector.finalize("invalid metadata")
=======
            for key in fields_to_check:
                try:
                    if metadata_version:
                        # Can't use getattr() as that triggers descriptor protocol which
                        # will fail due to no value for the instance argument.
                        try:
                            field_metadata_version = Metadata.__dict__[key].added
                        except KeyError:
                            exc = InvalidMetadata(key, f"unrecognized field: {key!r}")
                            collector.error(exc)
                            continue
                        field_age = _VALID_METADATA_VERSIONS.index(
                            field_metadata_version
                        )
                        if field_age > metadata_age:
                            field = _RAW_TO_EMAIL_MAPPING[key]
                            exc = InvalidMetadata(
                                field,
                                f"{field} introduced in metadata version "
                                f"{field_metadata_version}, not {metadata_version}",
                            )
                            collector.error(exc)
                            continue
                    getattr(ins, key)
                except InvalidMetadata as exc:
                    collector.error(exc)

            # Check for unclaimed extras in requires_dist markers
            try:
                provides_extra = ins.provides_extra
            except InvalidMetadata:
                provides_extra = None

            if provides_extra is not None:
                try:
                    requires_dist = ins.requires_dist
                except InvalidMetadata:
                    requires_dist = None

                if requires_dist is not None:
                    for req in requires_dist:
                        if req.marker is not None:
                            extra_names = _get_extra_names_from_marker(
                                req.marker._markers
                            )
                            for extra_name in extra_names:
                                canonical_extra = utils.canonicalize_name(extra_name)
                                if canonical_extra not in provides_extra:
                                    collector.error(
                                        InvalidMetadata(
                                            "requires-dist",
                                            f"extra {extra_name!r} is not declared in provides_extra",
                                        )
                                    )

            collector.finalize("invalid metadata")
>>>>>>> REPLACE