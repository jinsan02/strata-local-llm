`src/packaging/utils.py` 파일에 다음과 같이 수정했습니다:

1. `from collections.abc import Iterable` import 추가.
2. `parse_wheel_filename` 함수 시그니처에 `platforms: Iterable[str] | None = None` 키워드 전용 인자 추가.
3. `platforms`가 `None`이 아닌 경우:
    - `platforms`가 문자열(`str`)이면 `TypeError` 발생.
    - 주어진 플랫폼 이름들을 정규화(`.`/`-`/공백 → `_`, 소문자 변환)하여 집합 생성.
    - 휠 태그의 플랫폼 중 `any`이거나 정규화된 플랫폼 집합과 일치하는 것이 있으면 통과.
    - 일치하는 것이 없으면 `InvalidWheelFilename` 발생.
4. docstring에 `platforms` 파라미터 설명 및 `TypeError` 발생 사항 추가.