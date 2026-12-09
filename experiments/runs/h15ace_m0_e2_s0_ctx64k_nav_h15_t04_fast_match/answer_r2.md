테스트 파일 `tests/test_h15_t04_fast_match.py`를 생성했고, 모든 53개 테스트가 통과하며 기존 테스트 1412개도 깨지지 않았다.

생성된 테스트는 `_fast_match` 함수의 다음 동작을 검증한다:

1. **None 반환 케이스**: `~=`, `===` 연산자, `.*` 와일드카드, 로컬 버전(`+local`)이 있는 parsed 버전
2. **`>=` 연산자**: epoch, pre, post, dev 포함 직접 키 비교
3. **`<=` 연산자**: epoch, pre 포함 직접 키 비교
4. **`==` 연산자**: 정확한 일치 및 불일치 케이스 (epoch, pre, post, dev)
5. **`!=` 연산자**: 불일치/일치 케이스
6. **`<` 연산자**: 다른 epoch/release일 때 직접 비교, 같은 epoch/release일 때 spec이 pre/dev일 때 vs final일 때의 분기, post spec일 때 None 반환
7. **`>` 연산자**: 다른 epoch/release일 때 직접 비교, 같은 epoch/release일 때 spec이 dev/post일 때 vs final일 때의 분기 (pre carve-out)