기존 테스트 일부가 실패한다. 원인을 찾아 소스 코드를 고쳐라.

실패한 테스트: `tests/test_tags.py::TestIOSPlatforms::test_version_detection`, `tests/test_tags.py::TestIOSPlatforms::test_multiarch_detection`, `tests/test_tags.py::TestIOSPlatforms::test_ios_platforms`

```
================================== FAILURES ===================================
___________________ TestIOSPlatforms.test_version_detection ___________________
tests\test_tags.py:515: in test_version_detection
    assert platforms == [
E   AssertionError: assert ['ios_13_2_ar...phoneos', ...] == ['ios_13_2_ar...phoneos', ...]
E     
E     At index 1 diff: 'ios_13_3_arm64_iphoneos' != 'ios_13_1_arm64_iphoneos'
E     Left contains 2 more items, first extra item: 'ios_12_1_arm64_iphoneos'
E     Use -v to get more diff
__________________ TestIOSPlatforms.test_multiarch_detection __________________
tests\test_tags.py:534: in test_multiarch_detection
    assert platforms == ["ios_12_0_gothic_iphoneos"]
E   AssertionError: assert ['ios_12_0_go...hic_iphoneos'] == ['ios_12_0_gothic_iphoneos']
E     
E     Left contains 2 more items, first extra item: 'ios_12_1_gothic_iphoneos'
E     Use -v to get more diff
_____________________ TestIOSPlatforms.test_ios_platforms _____________________
tests\test_tags.py:544: in test_ios_platforms
    assert platforms == ["ios_12_0_arm64_iphoneos"]
E   AssertionError: assert ['ios_12_0_ar...m64_iphoneos'] == ['ios_12_0_arm64_iphoneos']
E     
E     Left contains 2 more items, first extra item: 'ios_12_1_arm64_iphoneos'
E     Use -v to get more diff
```

- 원인이 있는 곳을 고쳐라. 증상이 보이는 곳에 예외 처리를 덧붙이는 식으로 덮지 마라.
- 테스트 파일은 고치지 마라.
