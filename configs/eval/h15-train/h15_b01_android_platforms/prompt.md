기존 테스트 일부가 실패한다. 원인을 찾아 소스 코드를 고쳐라.

실패한 테스트: `tests/test_tags.py::TestAndroidPlatforms::test_non_android`, `tests/test_tags.py::TestAndroidPlatforms::test_detection`, `tests/test_tags.py::TestAndroidPlatforms::test_api_level`, `tests/test_tags.py::TestAndroidPlatforms::test_abi`

```
================================== FAILURES ===================================
____________________ TestAndroidPlatforms.test_non_android ____________________
tests\test_tags.py:604: in test_non_android
    assert list(tags.android_platforms(api_level=18, abi="x86_64")) == [
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
src\packaging\tags.py:872: in android_platforms
    raise TypeError(
E   TypeError: on non-Android platforms, the api_level and abi arguments are required
_____________________ TestAndroidPlatforms.test_detection _____________________
tests\test_tags.py:612: in test_detection
    assert list(tags.android_platforms()) == [
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
src\packaging\tags.py:872: in android_platforms
    raise TypeError(
E   TypeError: on non-Android platforms, the api_level and abi arguments are required
_____________________ TestAndroidPlatforms.test_api_level _____________________
tests\test_tags.py:623: in test_api_level
    assert list(tags.android_platforms(api_level=14, abi="x86")) == []
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
src\packaging\tags.py:872: in android_platforms
    raise TypeError(
E   TypeError: on non-Android platforms, the api_level and abi arguments are required
________________________ TestAndroidPlatforms.test_abi ________________________
tests\test_tags.py:641: in test_abi
    assert list(tags.android_platforms(api_level=16, abi="armeabi_v7a")) == [
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
src\packaging\tags.py:872: in android_platforms
    raise TypeError(
E   TypeError: on non-Android platforms, the api_level and abi arguments are required
```

- 원인이 있는 곳을 고쳐라. 증상이 보이는 곳에 예외 처리를 덧붙이는 식으로 덮지 마라.
- 테스트 파일은 고치지 마라.
