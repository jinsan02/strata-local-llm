<tool_call>
<function=edit_file>
<parameter=new_string>
def _max_bound(
    a: tuple[Version, bool], b: tuple[Version, bool]
) -> tuple[Version, bool]:
    """Return the larger (tighter) lower bound between *a* and *b*."""
    if a[0] > b[0]:
        return a
    if b[0] > a[0]:
        return b
    # Same version: exclusive (False) is stricter than inclusive (True)
    return (a[0], a[1] or b[1])  # keep False if either is False


def _min_bound(
    a: tuple[Version, bool], b: tuple[Version, bool]
) -> tuple[Version, bool]:
    """Return the smaller (tighter) upper bound between *a* and *b*."""
    if a[0] < b[0]:
        return a
    if b[0] < a[0]:
        return b
    # Same version: exclusive (False) is stricter than inclusive (True)
    return (a[0], a[1] and b[1])  # keep True only if both are True


class SpecifierSet(BaseSpecifier):
    """This class abstracts handling of a set of version specifiers.

    It can be passed a single specifier (``>=3.0``), a comma-separated list of
    specifiers (``>=3.0,!=3.1``), or no specifier at all.

    Instances are safe to serialize with :mod:`pickle`. They use a stable
    format so the same pickle can be loaded in future packaging
    releases.

    .. versionchanged:: 26.2

        Added a stable pickle format. Pickles created with
        packaging 26.2+ can be unpickled with future releases.
        Backward compatibility with pickles from
        packaging < 26.2 is supported but may be removed in a future
        release.
    """

    __slots__ = (
        "_canonicalized",
        "_has_arbitrary",
        "_is_unsatisfiable",
        "_prereleases",
        "_ranges",
        "_specs",
    )
=======
class SpecifierSet(BaseSpecifier):
    """This class abstracts handling of a set of version specifiers.

    It can be passed a single specifier (``>=3.0``), a comma-separated list of
    specifiers (``>=3.0,!=3.1``), or no specifier at all.

    Instances are safe to serialize with :mod:`pickle`. They use a stable
    format so the same pickle can be loaded in future packaging
    releases.

    .. versionchanged:: 26.2

        Added a stable pickle format. Pickles created with
        packaging 26.2+ can be unpickled with future releases.
        Backward compatibility with pickles from
        packaging < 26.2 is supported but may be removed in a future
        release.
    """

    __slots__ = (
        "_canonicalized",
        "_has_arbitrary",
        "_is_unsatisfiable",
        "_prereleases",
        "_ranges",
        "_specs",
    )
>>>>>>> REPLACE
</parameter>
<parameter=old_string>
class SpecifierSet(BaseSpecifier):
    """This class abstracts handling of a set of version specifiers.

    It can be passed a single specifier (``>=3.0``), a comma-separated list of
    specifiers (``>=3.0,!=3.1``), or no specifier at all.

    Instances are safe to serialize with :mod:`pickle`. They use a stable
    format so the same pickle can be loaded in future packaging
    releases.

    .. versionchanged:: 26.2

        Added a stable pickle format. Pickles created with
        packaging 26.2+ can be unpickled with future releases.
        Backward compatibility with pickles from
        packaging < 26.2 is supported but may be removed in a future
        release.
    """

    __slots__ = (
        "_canonicalized",
        "_has_arbitrary",
        "_is_unsatisfiable",
        "_prereleases",
        "_ranges",
        "_specs",
    )
>>>>>>> REPLACE
</parameter>
<parameter=path>
src/packaging/specifiers.py
</parameter>
</function>
</tool_call>