### EDIT: src/packaging/metadata.py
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

### EDIT: src/packaging/metadata.py
<<<<<<< SEARCH
    _process_import_namespaces = _process_import_names


class Metadata:
=======
    _process_import_namespaces = _process_import_names


def _check_extra_in_marker(
    marker_list: list[Any],
    provides_extra_set: set[utils.NormalizedName],
    collector: _ErrorCollector,
    raw_field_name: str,
) -> None:
    for item in marker_list:
        if isinstance(item, list):
            _check_extra_in_marker(item, provides_extra_set, collector, raw_field_name)
        elif isinstance(item, tuple):
            lhs, _, rhs = item
            if isinstance(lhs, Variable) and lhs.value == "extra" and isinstance(rhs, Value):
                if rhs.value not in provides_extra_set:
                    collector.error(InvalidMetadata(raw_field_name, f"extra {rhs.value!r} is not declared in provides_extra"))
            elif isinstance(rhs, Variable) and rhs.value == "extra" and isinstance(lhs, Value):
                if lhs.value not in provides_extra_set:
                    collector.error(InvalidMetadata(raw_field_name, f"extra {lhs.value!r} is not declared in provides_extra"))


class Metadata:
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
              try:
                  provides_extra_set = set(ins.provides_extra) if ins.provides_extra is not None else None
                  requires_dist_list = ins.requires_dist
                  if provides_extra_set is not None and requires_dist_list is not None:
                      for req in requires_dist_list:
                          if req.marker is not None:
                              _check_extra_in_marker(
                                  req.marker._markers,
                                  provides_extra_set,
                                  collector,
                                  "requires-dist",
                              )
              except InvalidMetadata:
                  # Skip if provides_extra or requires_dist validation failed
                  pass

              collector.finalize("invalid metadata")
>>>>>>> REPLACE