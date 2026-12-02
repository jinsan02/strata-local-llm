### EDIT: src/packaging/metadata.py
<<<<<<< SEARCH
  from . import licenses, requirements, specifiers, utils
  from . import version as version_module
  from .errors import ExceptionGroup, _ErrorCollector
=======
  from . import licenses, requirements, specifiers, utils
  from . import version as version_module
  from ._parser import Variable
  from .errors import ExceptionGroup, _ErrorCollector
>>>>>>> REPLACE

### EDIT: src/packaging/metadata.py
<<<<<<< SEARCH
  # The RawMetadata class attempts to make as few assumptions about the underlying
  # serialization formats as possible.
=======
  def _extract_extra_values(marker_ast):
      extras = set()
      if isinstance(marker_ast, list):
          for item in marker_ast:
              extras.update(_extract_extra_values(item))
      elif isinstance(marker_ast, tuple):
          lhs, op, rhs = marker_ast
          if op.serialize() in ("==", "!="):
              if isinstance(lhs, Variable) and lhs.value == "extra":
                  extras.add(rhs.value)
              elif isinstance(rhs, Variable) and rhs.value == "extra":
                  extras.add(lhs.value)
      return extras


  # The RawMetadata class attempts to make as few assumptions about the underlying
  # serialization formats as possible.
>>>>>>> REPLACE

### EDIT: src/packaging/metadata.py
<<<<<<< SEARCH
            collector.finalize("invalid metadata")

        return ins
=======
            # Check for undeclared extras in requires_dist markers
            try:
                provides_extras = ins.provides_extra
                requires_dists = ins.requires_dist
            except InvalidMetadata:
                pass  # Skip if either field had validation errors
            else:
                if provides_extras is not None:
                    declared = set(provides_extras)
                    for req in requires_dists or []:
                        if req.marker is not None:
                            for extra in _extract_extra_values(req.marker._markers):
                                if extra not in declared:
                                    collector.error(InvalidMetadata(
                                        "requires-dist",
                                        f"Extra {extra!r} in marker is not declared in provides_extra"
                                    ))

            collector.finalize("invalid metadata")

        return ins
>>>>>>> REPLACE