`src/packaging/ranges.py`의 `_tighten_no_prereleases` 함수를 구현했습니다.

- 마지막 인터벌의 exclusive upper bound가 최종 릴리즈(프리, 포스트, dev, local 없음)일 경우, 이를 `.dev0` 버전으로 스냅하여 반환합니다.
- 이를 통해 `prereleases=False` 설정 시 `to_specifier_set`이 `<V`와 같은 간결한 표기법으로 복원할 수 있도록 합니다.