### EDIT: src/packaging/metadata.py
<<<<<<< SEARCH
  from . import licenses, requirements, specifiers, utils
  from . import version as version_module
=======
  from . import _parser, licenses, requirements, specifiers, utils
  from . import version as version_module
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
                        f"duplicate extra {canonical!r} in {self.raw_name!r}"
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
    def _process_requires_dist(
        self,
        value: list[str],
    ) -> list[requirements.Requirement]:
        reqs = []
        try:
            for req in value:
                reqs.append(requirements.Requirement(req))
        except requirements.InvalidRequirement as exc:
            raise self._invalid_metadata(
                f"{req!r} is invalid for {self.raw_name!r}", cause=exc
            ) from exc
        else:
            return reqs
=======
    def _process_requires_dist(
        self,
        value: list[str],
    ) -> list[requirements.Requirement]:
        reqs = []
        try:
            for req in value:
                reqs.append(requirements.Requirement(req))
        except requirements.InvalidRequirement as exc:
            raise self._invalid_metadata(
                f"{req!r} is invalid for {self.raw_name!r}", cause=exc
            ) from exc
        else:
            provided_extras_raw = self._raw.get("provides_extra")
            if provided_extras_raw is not None:
                try:
                    provided_extras = {utils.canonicalize_name(e, validate=True) for e in provided_extras_raw}
                except utils.InvalidName:
                    provided_extras = None
            else:
                provided_extras = None

            if provided_extras is not None:
                for req in reqs:
                    if req.marker is not None:
                        self._check_extra_markers(req.marker, provided_extras, req.name)
            return reqs

    def _check_extra_markers(
        self,
        marker: Any,
        provided_extras: set[str],
        req_name: str,
    ) -> None:
        if isinstance(marker, list):
            for item in marker:
                self._check_extra_markers(item, provided_extras, req_name)
        elif isinstance(marker, str):
            return
        elif isinstance(marker, tuple):
            lhs, op, rhs = marker
            op_str = op.serialize() if hasattr(op, "serialize") else str(op)
            if op_str in ("==", "!="):
                var = None
                val = None
                if isinstance(lhs, _parser.Variable) and lhs.value == "extra":
                    var, val = lhs, rhs
                elif isinstance(rhs, _parser.Variable) and rhs.value == "extra":
                    var, val = rhs, lhs
                if var is not None and isinstance(val, _parser.Value):
                    try:
                        canonical = utils.canonicalize_name(val.value)
                    except utils.InvalidName:
                        continue
                    if canonical not in provided_extras:
                        raise self._invalid_metadata(
                            f"extra {canonical!r} in {self.raw_name!r} not declared in provides-extra"
                        )
>>>>>>> REPLACE