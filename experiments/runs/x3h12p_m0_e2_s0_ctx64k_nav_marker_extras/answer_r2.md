다음 두 파일에 기능을 추가했습니다.

### EDIT: src/packaging/markers.py
```python
<<<<<<< SEARCH
    return _repair_python_full_version(current_environment)


class Marker:
=======
    return _repair_python_full_version(current_environment)


def _referenced_extras(markers: MarkerList) -> frozenset[str]:
    """Recursively collect all extra names referenced in a marker tree.

    Looks for comparisons against ``extra`` (e.g. ``extra == "foo"``) and
    membership checks in ``extras`` (e.g. ``"foo" in extras``).  Names are
    returned canonicalised.
    """
    extras: set[str] = set()
    for item in markers:
        if isinstance(item, list):
            extras |= _referenced_extras(item)
        elif isinstance(item, tuple):
            lhs, op, rhs = item
            # Check for extra comparisons: extra == "name" or "name" == extra
            if (
                isinstance(lhs, Variable)
                and lhs.value == "extra"
                and isinstance(rhs, Value)
            ):
                extras.add(canonicalize_name(rhs.value))
            elif (
                isinstance(rhs, Variable)
                and rhs.value == "extra"
                and isinstance(lhs, Value)
            ):
                extras.add(canonicalize_name(lhs.value))
            # Check for extras membership: "name" in extras
            elif (
                isinstance(rhs, Variable)
                and rhs.value in MARKERS_ALLOWING_SET
                and isinstance(lhs, Value)
            ):
                extras.add(canonicalize_name(lhs.value))
    return frozenset(extras)


class Marker:
>>>>>>> REPLACE
```

```python
<<<<<<< SEARCH
        .. versionadded:: 26.4
        """
        return _evaluate_markers(self._markers, environment)


def _pep440_python_full_version(python_full_version: str) -> str:
=======
        .. versionadded:: 26.4
        """
        return _evaluate_markers(self._markers, environment)

    def referenced_extras(self) -> frozenset[str]:
        """Return the set of extra names referenced in this marker.

        Scans the marker expression for all comparisons against ``extra``
        (e.g. ``extra == "foo"``, ``"foo" == extra``) and all membership
        checks in ``extras`` (e.g. ``"foo" in extras``, ``"foo" not in extras``).
        Names are returned in their canonicalised form.

        ``&`` / ``|`` combined markers are handled recursively.
        Markers that do not reference any extra return an empty frozenset.

        :returns: A frozenset of canonicalised extra names.

        .. versionadded:: 26.5
        """
        return _referenced_extras(self._markers)


def _pep440_python_full_version(python_full_version: str) -> str:
>>>>>>> REPLACE
```

### EDIT: src/packaging/requirements.py
```python
<<<<<<< SEARCH
        if self.marker:
            yield f"; {self.marker}"

    def __getstate__(self) -> tuple[str, bool | None, tuple[bool | None, ...]]:
=======
        if self.marker:
            yield f"; {self.marker}"

    @property
    def marker_extras(self) -> frozenset[str]:
        """The extra names referenced in the requirement's marker.

        Returns an empty frozenset if the requirement has no marker.
        """
        if self.marker is None:
            return frozenset()
        return self.marker.referenced_extras()

    def __getstate__(self) -> tuple[str, bool | None, tuple[bool | None, ...]]:
>>>>>>> REPLACE
```

### 변경 요약
- `src/packaging/markers.py`: `_referenced_extras()` 재귀 헬퍼 함수와 `Marker.referenced_extras()` 메서드를 추가했습니다. 마커 트리를 순회하며 `extra` 변수 비교(`==`, `!=`)와 `extras` 멤버십 연산(`in`, `not in`)에 등장하는 extra 이름을 정규화하여 `frozenset`으로 반환합니다.
- `src/packaging/requirements.py`: `Requirement.marker_extras` property를 추가했습니다. 마커가 없으면 빈 `frozenset`, 있으면 해당 마커의 `referenced_extras()` 결과를 반환합니다.
- 기존 문자열화, 비교, 해시, 평가 동작은 전혀 건드리지 않았습니다.