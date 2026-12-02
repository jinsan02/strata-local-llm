EDIT: src/packaging/metadata.py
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
        seen = set()
        try:
            for name in value:
                canonical = utils.canonicalize_name(name, validate=True)
                if canonical in seen:
                    raise self._invalid_metadata(
                        f"{name!r} is a duplicate provides-extra"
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
EDIT: src/packaging/metadata.py
<<<<<<< SEARCH
from . import licenses, requirements, specifiers, utils
from . import version as version_module
from .errors import ExceptionGroup, _ErrorCollector
=======
from . import licenses, requirements, specifiers, utils
from . import version as version_module
from ._parser import Variable, Value
from .errors import ExceptionGroup, _ErrorCollector
>>>>>>> REPLACE
EDIT: src/packaging/metadata.py
<<<<<<< SEARCH
    _process_import_namespaces = _process_import_names


class Metadata:
=======
    _process_import_namespaces = _process_import_names


def _check_extra_markers(
    requires_dist: list[requirements.Requirement],
    provides_extra: list[utils.NormalizedName],
    collector: _ErrorCollector,
) -> None:
    provided = set(provides_extra)
    for req in requires_dist:
        if req.marker is None:
            continue
        _check_marker_for_extra(req.marker._markers, provided, req.name, collector)


def _check_marker_for_extra(
    markers: list[Any],
    provided: set[utils.NormalizedName],
    req_name: str,
    collector: _ErrorCollector,
) -> None:
    for item in markers:
        if isinstance(item, str):  # 'and' or 'or'
            continue
        if isinstance(item, list):  # nested group
            _check_marker_for_extra(item, provided, req_name, collector)
            continue
        # It's a tuple: (lhs, op, rhs)
        lhs, op, rhs = item
        if isinstance(lhs, Variable) and lhs.value == "extra" and isinstance(rhs, Value):
            extra_name = rhs.value
            if extra_name not in provided:
                collector.error(InvalidMetadata(
                    "requires-dist",
                    f"{extra_name!r} in marker for {req_name!r} is not in provides-extra",
                ))
        elif isinstance(rhs, Variable) and rhs.value == "extra" and isinstance(lhs, Value):
            extra_name = lhs.value
            if extra_name not in provided:
                collector.error(InvalidMetadata(
                    "requires-dist",
                    f"{extra_name!r} in marker for {req_name!r} is not in provides-extra",
                ))


class Metadata:
>>>>>>> REPLACE
<<<<<<< SEARCH
    @classmethod
    def from_raw(cls, data: RawMetadata, *, validate: bool = True) -> Metadata:
        """Create an instance from :class:`RawMetadata`.

        If *validate* is true, all metadata will be validated and all related
        exceptions will be gathered and raised as an :class:`ExceptionGroup`;
        otherwise, validation happens per attribute when it is accessed.
        """
        ins = cls()
        ins._raw = data.copy()  # Mutations occur due to caching enriched values.

        if validate:
            collector = _ErrorCollector()
            metadata_version = None
            with collector.collect(InvalidMetadata):
                metadata_version = ins.metadata_version
                metadata_age = _VALID_METADATA_VERSIONS.index(metadata_version)

            # Make sure to check for the fields that are present, the required
            # fields (so their absence can be reported).
            fields_to_check = frozenset(ins._raw) | _REQUIRED_ATTRS
            # Remove fields that have already been checked.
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
    @classmethod
    def from_raw(cls, data: RawMetadata, *, validate: bool = True) -> Metadata:
        """Create an instance from :class:`RawMetadata`.

        If *validate* is true, all metadata will be validated and all related
        exceptions will be gathered and raised as an :class:`ExceptionGroup`;
        otherwise, validation happens per attribute when it is accessed.
        """
        ins = cls()
        ins._raw = data.copy()  # Mutations occur due to caching enriched values.

        if validate:
            collector = _ErrorCollector()
            metadata_version = None
            with collector.collect(InvalidMetadata):
                metadata_version = ins.metadata_version
                metadata_age = _VALID_METADATA_VERSIONS.index(metadata_version)

            # Validate provides_extra and requires_dist first to get their enriched values
            provides_extra_valid = False
            requires_dist_valid = False
            validated_provides_extra: list[utils.NormalizedName] | None = None
            validated_requires_dist: list[requirements.Requirement] | None = None

            if "provides_extra" in data:
                try:
                    validated_provides_extra = ins.provides_extra
                    provides_extra_valid = True
                except InvalidMetadata:
                    pass

            if "requires_dist" in data:
                try:
                    validated_requires_dist = ins.requires_dist
                    requires_dist_valid = True
                except InvalidMetadata:
                    pass

            # Make sure to check for the fields that are present, the required
            # fields (so their absence can be reported).
            fields_to_check = frozenset(ins._raw) | _REQUIRED_ATTRS
            # Remove fields that have already been checked.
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

            # Check for undeclared extras if both fields were valid
            if provides_extra_valid and validated_provides_extra is not None:
                if requires_dist_valid and validated_requires_dist is not None:
                    _check_extra_markers(
                        validated_requires_dist, validated_provides_extra, collector
                    )

            collector.finalize("invalid metadata")

        return ins
>>>>>>> REPLACE