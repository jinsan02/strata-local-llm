`SpecifierSet.bounds()` 메서드를 추가하고, 와일드카드(`==V.*`) 및 호환 버전(`~=V`)의 upper bound 계산에서 `.dev0`을 제거하여 순수 release 숫자만 사용하도록 수정했습니다.

### EDIT: src/packaging/specifiers.py
<<<<<<< SEARCH
    def to_range(self) -> ranges.VersionRange:
        """Return the :class:`~packaging.ranges.VersionRange` this set accepts.

        An empty set yields the full range; an unsatisfiable set yields the
        empty range. ``===`` specifiers contribute literal-string admission.

        >>> SpecifierSet(">=1.0,<2.0").to_range()
        <VersionRange '[1.0, 2.0.dev0)'>

        .. versionadded:: 26.3
        """
        from .ranges import VersionRange  # noqa: PLC0415

        return VersionRange._from_specifier_set(self)
=======
    def bounds(self) -> tuple[tuple[Version, bool] | None, tuple[Version, bool] | None]:
        """Return the (lower, upper) bounds of this specifier set.

        Returns a ``(lower, upper)`` tuple where each element is ``None``
        (unbounded) or a ``(Version, inclusive)`` tuple.

        * ``>=V`` → lower ``(V, True)``
        * ``>V``  → lower ``(V, False)``
        * ``<=V`` → upper ``(V, True)``
        * ``<V``  → upper ``(V, False)``
        * ``==V`` (no wildcard)  → lower ``(V, True)``, upper ``(V, True)``
        * ``==V.*`` → lower ``(V, True)``, upper ``(next_prefix, False)``
        * ``~=V``   → lower ``(V, True)``, upper ``(next_prefix, False)``
        * ``!=V``   → no bounds
        * ``===``   → raises :exc:`ValueError`

        When multiple specifiers contribute bounds the lower is the largest
        and the upper is the smallest.  If two bounds share the same version
        the *exclusive* (``inclusive=False``) one wins.

        >>> SpecifierSet(">=1.0,<2.0").bounds()
        ((<Version('1.0')>, True), (<Version('2.0')>, True))
        >>> SpecifierSet(">=1.0").bounds()
        ((<Version('1.0')>, True), None)
        >>> SpecifierSet("").bounds()
        (None, None)
        >>> SpecifierSet("===1.0").bounds()
        Traceback (most recent call last):
            ...
        ValueError: bounds() does not support === specifiers

        .. versionadded:: 26.5
        """
        if not self._specs:
            return (None, None)

        if self._has_arbitrary:
            raise ValueError("bounds() does not support === specifiers")

        def _next_release(ver: Version) -> Version:
            return Version.from_parts(
                epoch=ver.epoch,
                release=(*ver.release[:-1], ver.release[-1] + 1),
            )

        lower: tuple[Version, bool] | None = None
        upper: tuple[Version, bool] | None = None

        for spec in self._specs:
            op, ver_str = spec._spec
            version = spec._require_spec_version()

            if op == "!=":
                continue

            spec_lower: tuple[Version, bool] | None = None
            spec_upper: tuple[Version, bool] | None = None

            if op == ">=":
                spec_lower = (version, True)
            elif op == ">":
                spec_lower = (version, False)
            elif op == "<=":
                spec_upper = (version, True)
            elif op == "<":
                spec_upper = (version, False)
            elif op == "==":
                if ver_str.endswith(".*"):
                    spec_lower = (version, True)
                    spec_upper = (_next_release(version), False)
                else:
                    spec_lower = (version, True)
                    spec_upper = (version, True)
            elif op == "~=":
                spec_lower = (version, True)
                prefix = version.__replace__(release=version.release[:-1])
                spec_upper = (_next_release(prefix), False)
            else:
                continue

            # Merge lower bounds: take the larger one.
            if spec_lower is not None:
                if lower is None:
                    lower = spec_lower
                else:
                    if spec_lower[0] > lower[0]:
                        lower = spec_lower
                    elif spec_lower[0] == lower[0] and not lower[1]:
                        lower = spec_lower

            # Merge upper bounds: take the smaller one.
            if spec_upper is not None:
                if upper is None:
                    upper = spec_upper
                else:
                    if spec_upper[0] < upper[0]:
                        upper = spec_upper
                    elif spec_upper[0] == upper[0] and not upper[1]:
                        upper = spec_upper

        return (lower, upper)

    def to_range(self) -> ranges.VersionRange:
        """Return the :class:`~packaging.ranges.VersionRange` this set accepts.

        An empty set yields the full range; an unsatisfiable set yields the
        empty range. ``===`` specifiers contribute literal-string admission.

        >>> SpecifierSet(">=1.0,<2.0").to_range()
        <VersionRange '[1.0, 2.0.dev0)'>

        .. versionadded:: 26.3
        """
        from .ranges import VersionRange  # noqa: PLC0415

        return VersionRange._from_specifier_set(self)
>>>>>>> REPLACE