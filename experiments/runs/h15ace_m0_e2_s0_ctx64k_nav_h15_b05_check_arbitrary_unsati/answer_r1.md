수정 완료.

**원인:** `src/packaging/specifiers.py`의 `_check_arbitrary_unsatisfiable` 메서드(1222-1227 줄)에서 `candidate is None` 조건이 잘못되어 있었다.

- `===1.0a1`, `===1.0.dev0`: `coerce_version()`이 `Version` 객체를 반환하므로 `candidate`는 `None`이 아니다. `is_prerelease=True`이고 `prereleases=False`이므로 `is_unsatisfiable()`가 True여야 하지만, `candidate is None` 조건이 False라 스킵되어 `standard` spec이 없으면 False(=satisfiable)로 잘못 반환되었다.
- `===foobar`: `coerce_version("foobar")`는 `None`을 반환하므로 `candidate is None` 조건은 True지만, 이어서 `candidate.is_prerelease`를 호출하면 `AttributeError: 'NoneType' object has no attribute 'is_prerelease'`가 발생했다.

**수정:** `candidate is None` → `candidate is not None`으로 변경하여, `candidate`가 유효한 `Version` 객체일 때만 `is_prerelease`를 참조하도록 했다.