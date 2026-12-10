### EDIT: src/packaging/metadata.py
<<<<<<< SEARCH
  from . import licenses, requirements, specifiers, utils
  from . import version as version_module
  from .errors import ExceptionGroup, _ErrorCollector
=======
  from . import licenses, requirements, specifiers, utils
  from . import version as version_module
  from ._parser import Op, Value, Variable
  from .errors import ExceptionGroup, _ErrorCollector
>>>>>>> REPLACE

### EDIT: src/packaging/metadata.py
<<<<<<< SEARCH
  _REQUIRED_ATTRS = frozenset(["metadata_version", "name", "version"])


  class _Validator(Generic[T]):
=======
  _REQUIRED_ATTRS = frozenset(["metadata_version", "name", "version"])


  def _get_declared_extras(marker_list: list) -> set[str]:
      """Extract extra names from a marker list for validation."""
      declared: set[str] = set()
      for item in marker_list:
          if isinstance(item, str):
              continue
          if isinstance(item, tuple):
              lhs, op, rhs = item
              op_str = op.serialize()
              if op_str in ("==", "!="):
                  if isinstance(lhs, Variable) and lhs.value == "extra" and isinstance(rhs, Value):
                      declared.add(rhs.value)
                  elif isinstance(rhs, Variable) and rhs.value == "extra" and isinstance(lhs, Value):
                      declared.add(lhs.value)
          elif isinstance(item, list):
              declared.update(_get_declared_extras(item))
      return declared


  class _Validator(Generic[T]):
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
                  normalized = utils.canonicalize_name(name, validate=True)
                  if normalized in seen:
                      raise self._invalid_metadata("duplicate provides-extra")
                  seen.add(normalized)
                  normalized_names.append(normalized)
          except utils.InvalidName as exc:
              raise self._invalid_metadata(
                  f"{name!r} is invalid for {self.raw_name!r}", cause=exc
              ) from exc
          else:
              return normalized_names
>>>>>>> REPLACE

### EDIT: src/packaging/metadata.py
<<<<<<< SEARCH
                except InvalidMetadata as exc:
                    collector.error(exc)

            collector.finalize("invalid metadata")

        return ins
=======
                except InvalidMetadata as exc:
                    collector.error(exc)

            # Check for undeclared extras in requires_dist markers
            try:
                provides_extra = ins.provides_extra
            except InvalidMetadata:
                provides_extra = None
            try:
                requires_dist = ins.requires_dist
            except InvalidMetadata:
                requires_dist = None

            if provides_extra is not None and requires_dist is not None:
                provides_extra_set = set(provides_extra)
                for req in requires_dist:
                    if req.marker is not None:
                        for extra in _get_declared_extras(req.marker._markers):
                            if extra not in provides_extra_set:
                                collector.error(
                                    InvalidMetadata(
                                        "requires-dist",
                                        f"extra {extra!r} is not declared in provides-extra",
                                    )
                                )

            collector.finalize("invalid metadata")

        return ins
>>>>>>> REPLACE