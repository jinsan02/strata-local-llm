모든 테스트가 통과했습니다 (145개 새 테스트 + 기존 51,523개 테스트 모두 통과).

**작성 내용 요약:**

새 파일 `tests/test_t3_version_properties.py`를 만들고 다음 9개 속성에 대한 파라미터라이즈드 테스트를 작성했습니다:

| 클래스/속성 | 테스트 케이스 수 | 설명 |
|---|---|---|
| `TestPublic` | 17 | epoch, local(제거됨), pre/post/dev 포함 버전 |
| `TestBaseVersion` | 18 | pre/post/dev/local이 모두 제거되고 epoch!release만 남음 |
| `TestLocal` | 17 | local이 없으면 `None`, 있으면 `.`로 joined된 문자열 |
| `TestIsPrerelease` | 15 | `_pre` 또는 `_dev`가 있으면 `True` |
| `TestIsPostrelease` | 17 | `_post`가 있으면 `True` (post0 포함) |
| `TestIsDevrelease` | 16 | `_dev`가 있으면 `True` (dev0 포함) |
| `TestMajorMinorMicro` | 28 | 릴리스 길이 1/2/3/4/5, epoch/pre/post/dev/local 조합 |

각 테스트는 현재 코드에서 모두 통과하며, 속성 구현이 잘못 고쳐지면 실패하여 문제를 알려줍니다.