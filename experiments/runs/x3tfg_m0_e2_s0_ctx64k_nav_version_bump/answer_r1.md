The implementation looks correct. Let me verify the logic with the examples from the spec:

1. `Version("1").bump("micro")` → release=(1,), index=2, index >= len(release), extend to [0, 0, 1], set release[2]=1 → (1, 0, 1) → `1.0.1` ✓
2. `Version("1.2.3.4").bump("minor")` → release=(1,2,3,4), index=1, release[1]=3, release[2:]=[0,0] → (1,3,0,0) → `1.3.0.0` ✓
3. `Version("2!1.2.3rc1.post2.dev3+abc").bump("micro")` → epoch=2, release=(1,2,3), index=2, release[2]=4, release[3:]=[] → (1,2,4), pre/post/dev/local cleared → `2!1.2.4` ✓
4. `Version("1.2.3").bump("major")` → release=(1,2,3), index=0, release[0]=2, release[1:]=[0,0] → (2,0,0) → `2.0.0` ✓

All examples match the spec. The implementation:
- Adds the `bump(part: str) -> Version` method to the `Version` class
- Validates `part` is one of `"major"`, `"minor"`, `"micro"` (case-sensitive), raises `ValueError` otherwise
- Increments the specified release component by 1, zeros out all subsequent components
- Extends the release tuple if needed (e.g., `1` → micro → `1.0.1`)
- Preserves epoch, clears pre/post/dev/local
- Returns a new `Version` without modifying the original

수정 내용: `src/packaging/version.py`의 `Version` 클래스에 `bump(part: str) -> Version` 메서드를 추가했습니다. 이 메서드는 `part`가 `"major"`, `"minor"`, `"micro"` 중 하나일 때 해당 release 숫자를 1 올리고 뒤의 숫자를 0으로 만듭니다. 올릴 자리가 없으면 release 길이를 늘리고, epoch는 유지하며 pre/post/dev/local은 모두 버립니다. 유효하지 않은 `part` 값이면 `ValueError`를 던집니다.