테스트 파일 `tests/test_t3_version_properties.py`를 새로 만들었습니다. 121개 테스트가 모두 통과합니다.

**포함된 테스트 클래스:**
- `TestPublic` — epoch, local, pre/post/dev 조합 등 11개 케이스
- `TestBaseVersion` — epoch, pre/post/dev/local, 복합 버전 등 13개 케이스
- `TestLocal` — simple, multi-part, underscore/dash separator, epoch/pre/post/dev 조합 등 12개 케이스
- `TestIsPrerelease` — pre(a/b/rc), dev, dev0, pre0, post만 있는 경우 등 15개 케이스
- `TestIsPostrelease` — post0, post456, pre/post/dev 조합 등 12개 케이스
- `TestIsDevrelease` — dev0, dev456, post/dev 조합 등 12개 케이스
- `TestMajor` — 1/2/3/4개 release, epoch, pre/post/dev/local, 큰 숫자 등 11개 케이스
- `TestMinor` — 1/2/3개 release, epoch, pre/post/dev/local 등 11개 케이스
- `TestMicro` — 1/2/3/4/5개 release, epoch, pre/post/dev/local 등 13개 케이스
- `TestCombinedProperties` — 여러 속성을 동시에 검증하는 13개 케이스 (post0.dev0, release 길이 1/2/4/5 등)