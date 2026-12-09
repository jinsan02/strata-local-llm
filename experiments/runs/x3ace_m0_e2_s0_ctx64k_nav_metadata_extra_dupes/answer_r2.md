### EDIT: src/packaging/metadata.py
<<<<<<< SEARCH
from . import licenses, requirements, specifiers, utils
=======
from . import licenses, markers, requirements, specifiers, utils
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
        seen = set()
        try:
            for name in value:
                canonical = utils.canonicalize_name(name, validate=True)
                if canonical in seen:
                    raise self._invalid_metadata(
                        f"Duplicate provides_extra value: {name!r}"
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
    _REQUIRED_ATTRS = frozenset(["metadata_version", "name", "version"])


class _Validator(Generic[T]):
=======
    _REQUIRED_ATTRS = frozenset(["metadata_version", "name", "version"])


def _get_marker_extras(marker: markers.Marker) -> set[str]:
    extras = set()

    def _walk(node):
        if isinstance(node, list):
            for item in node:
                _walk(item)
        elif isinstance(node, tuple):
            lhs, op, rhs = node
            op_str = op.serialize()
            if op_str in ("==", "!="):
                if isinstance(lhs, markers.Variable) and lhs.value == "extra" and isinstance(rhs, markers.Value):
                    extras.add(utils.canonicalize_name(rhs.value))
                elif isinstance(rhs, markers.Variable) and rhs.value == "extra" and isinstance(lhs, markers.Value):
                    extras.add(utils.canonicalize_name(lhs.value))

    _walk(marker._markers)
    return extras


class _Validator(Generic[T]):
>>>>>>> REPLACE

### EDIT: src/packaging/metadata.py
<<<<<<< SEARCH
                  except InvalidMetadata as exc:
                      collector.error(exc)

              collector.finalize("invalid metadata")
=======
                  except InvalidMetadata as exc:
                      collector.error(exc)

              # Check for undeclared extras in requires_dist markers
              if ins.provides_extra is not None and ins.requires_dist is not None:
                  provided_extras = set(ins.provides_extra)
                  for req in ins.requires_dist:
                      if req.marker:
                          for extra in _get_marker_extras(req.marker):
                              if extra not in provided_extras:
                                  collector.error(
                                      InvalidMetadata(
                                          "requires-dist",
                                          f"Extra {extra!r} in requires_dist is not declared in provides_extra",
                                      )
                                  )

              collector.finalize("invalid metadata")
>>>>>>> REPLACE