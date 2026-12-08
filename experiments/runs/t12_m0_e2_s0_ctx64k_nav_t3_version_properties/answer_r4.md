새 파일 `tests/test_t3_version_properties.py`를 작성했다. 다음 속성들에 대한 테스트를 포함한다:

- **public**: 로컬 버전(`+...`)을 제외한 공개 버전 문자열 (에포크, 프리/포스트/dev 포함)
- **base_version**: 프리, 포스트, dev, 로컬 세그먼트를 모두 제거한 기본 버전 (에포크 포함)
- **local**: 로컬 버전 문자열 또는 `None`
- **is_prerelease**: `_pre` 또는 `_dev`가 있으면 `True`
- **is_postrelease**: `_post`가 있으면 `True`
- **is_devrelease**: `_dev`가 있으면 `True`
- **major/minor/micro**: 릴리스 튜플의 첫/둘/셋째 요소 (없으면 0)

각 속성에 대해 에포크, 프리/포스트/dev, 로컬 버전, `post0`/`dev0`/`a0` 등 0 번호, 릴리스 길이 1·2·3 이상 버전을 모두 커버한다.