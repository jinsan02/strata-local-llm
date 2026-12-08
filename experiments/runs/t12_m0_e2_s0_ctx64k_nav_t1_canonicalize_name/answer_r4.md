테스트 파일 `tests/test_t1_canonicalize_name.py`를 새 파일로 생성했다. 기존 파일은 수정하지 않았다.

**생성된 파일 내용 요약:**

- **`TestCanonicalizeNameBasics`**: 대소문자 변환, `_`/`.` → `-` 변환, 연속 구분자(`--`) 압축, 선행/후행 하이픈 보존, 단일 문자/숫자, 빈 문자열 등 기본 정규화 동작 테스트
- **`TestCanonicalizeNameValidate`**: `validate=True`일 때 유효한 이름은 통과하고, `_`/`.`/하이픈으로 시작하거나 끝나는 이름, 공백 포함 이름, 빈 문자열 등은 `InvalidName` 예외를 일으킴. `validate=False`는 무효 이름도 통과
- **`TestIsNormalizedName`**: 정규화된 이름(`^[a-z0-9]+(-[a-z0-9]+)*$`) 판정 — 대문자, `_`, `.`, 선행/후행 하이픈, 연속 하이픈, 공백, 특수문자는 `False`, 소문자 알파벳+숫자+하이픈 조합은 `True`. `canonicalize_name` 결과와의 라운드트립 관계도 검증

이 테스트들은 현재 `src/packaging/utils.py`의 구현에 맞춰 작성되었으므로 현재 코드에서는 모두 통과하며, 코드를 잘못 고쳤을 때 실패하여 문제를 알려준다.