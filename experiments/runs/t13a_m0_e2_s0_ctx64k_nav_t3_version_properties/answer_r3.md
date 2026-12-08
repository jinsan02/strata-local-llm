새 테스트 파일 `tests/test_t3_version_properties.py`를 만들었습니다. 기존 코드에서 111개 테스트가 모두 통과하며, 기존 테스트 전체(51489개)와 함께 통과 확인했습니다.

테스트 커버리지:
- **public**: epoch, pre, post, dev, local, release 길이 1~4, post0, dev0, 다중 local 파트
- **base_version**: epoch, pre/post/dev/local 제거 후 epoch!release 형태
- **local**: None, 단순, 다중 파트, 숫자, 혼합, 모든 세그먼트 조합
- **is_prerelease**: alpha/beta/rc/dev/Dev0는 True, post/post0는 False
- **is_postrelease**: post0/post1 모두 True, 일반 릴리스는 False
- **is_devrelease**: dev0/dev1 모두 True, 일반 릴리스는 False
- **major/minor/micro**: release 길이 1/2/3/4, epoch, 모든 세그먼트 조합