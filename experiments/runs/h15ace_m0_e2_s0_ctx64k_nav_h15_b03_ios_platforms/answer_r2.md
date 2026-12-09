수정 내용을 요약하면:

**원인**: `ios_platforms()` 함수에서 현재 버전(`version[0], version[1]`)을 먼저 yield한 후, 같은 버전의 minor 버전을 다시 반복하는 `range(version[1] + 1, -1, -1)` 로직으로 인해 현재 버전이 중복으로 생성되었다.

**수정**: `range(version[1] + 1, -1, -1)` → `range(version[1] - 1, -1, -1)`로 변경하여, 이미 yield한 현재 minor 버전을 두 번째 loop에서 건너뛰도록 했다. 이로 인해 각 버전이 정확히 한 번만 생성된다.