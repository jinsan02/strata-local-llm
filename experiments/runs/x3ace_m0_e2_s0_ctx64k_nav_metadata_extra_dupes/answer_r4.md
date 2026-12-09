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
        seen: set[utils.NormalizedName] = set()
        try:
            for name in value:
                canonical = utils.canonicalize_name(name, validate=True)
                if canonical in seen:
                    raise self._invalid_metadata(
                        f"Duplicate extra name {canonical!r} in provides-extra"
                    )
                seen.add(canonical)
                normalized_names.append(canonical)
        except utils.InvalidName as exc:
            raise self._invalid_metadata(
                f"{name!r} is invalid for {self.raw_name!r}", cause=exc
            ) from exc
        else:
            return normalized_names
>>>>>>> REPLACE
### EDIT: src/packaging/metadata.py
<<<<<<< SEARCH
    def _process_import_namespaces(self, _value: list[str]) -> list[str]:
        return _process_import_names(_value)


class Metadata:
=======
    def _process_import_namespaces(self, _value: list[str]) -> list[str]:
        return _process_import_names(_value)


def _extract_extra_values_from_markers(
    marker: markers.MarkerList,
) -> set[str]:
    """Extract all extra values from marker comparisons."""
    extras: set[str] = set()
    if isinstance(marker, list):
        for item in marker:
            extras.update(_extract_extra_values_from_markers(item))
    elif isinstance(marker, tuple):
        lhs, op, rhs = marker
        if op.serialize() == "==":
            if isinstance(lhs, markers.Variable) and lhs.value == "extra":
                if isinstance(rhs, markers.Value):
                    extras.add(rhs.value)
            elif isinstance(rhs, markers.Variable) and rhs.value == "extra":
                if isinstance(lhs, markers.Value):
                    extras.add(lhs.value)
    return extras


class Metadata:
>>>>>>> REPLACE
### EDIT: src/packaging/metadata.py
<<<<<<< SEARCH
        if validate:
            collector = _ErrorCollector()
            metadata_version = None
            with collector.collect(InvalidMetadata):
                metadata_version = ins.metadata_version
                metadata_age = _VALID_METADATA_VERSIONS.index(metadata_version)

            # Make sure to check for the fields that are present, the required
            # fields (so their absence can be reported).
            fields_to_check = frozenset(ins._raw) | _REQUIRED_ATTRS
            fields_to_check -= {"metadata_version"}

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

        return ins
=======
        if validate:
            collector = _ErrorCollector()
            metadata_version = None
            with collector.collect(InvalidMetadata):
                metadata_version = ins.metadata_version
                metadata_age = _VALID_METADATA_VERSIONS.index(metadata_version)

            # Make sure to check for the fields that are present, the required
            # fields (so their absence can be reported).
            fields_to_check = frozenset(ins._raw) | _REQUIRED_ATTRS
            fields_to_check -= {"metadata_version"}

            has_provides_extra_error = False
            has_requires_dist_error = False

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
                    if key == "provides_extra":
                        has_provides_extra_error = True
                    elif key == "requires_dist":
                        has_requires_dist_error = True

            # Check for undeclared extras in requires_dist markers
            if not has_provides_extra_error and not has_requires_dist_error:
                provides_extra = ins._raw.get("provides_extra")
                requires_dist = ins._raw.get("requires_dist")
                if provides_extra is not None and requires_dist is not None:
                    declared_extras = set(ins.provides_extra)
                    for req in ins.requires_dist:
                        if req.marker is not None:
                            marker_extras = _extract_extra_values_from_markers(
                                req.marker._markers
                            )
                            for extra in marker_extras:
                                if extra not in declared_extras:
                                    collector.error(
                                        InvalidMetadata(
                                            "requires-dist",
                                            f"Extra {extra!r} in requires_dist "
                                            f"not declared in provides_extra",
                                        )
                                    )

            collector.finalize("invalid metadata")

        return ins
>>>>>>> REPLACE