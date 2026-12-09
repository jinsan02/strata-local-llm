수정을 완료했습니다. 

**변경 내용:** `src/packaging/_parser.py`의 `_try_parse_specifier_set` 함수에서 공백이나 빈 아이템이 포함된 specifier를 검증하는 로직을 추가했습니다. 

기존 코드는 `len(specifiers) == commas` 조건으로 후행 콤마(예: `>=1.0,`)만 허용하도록 했으나, 이 조건은 중간에 빈 아이템이 있는 경우(`,>=1.0`, `>=1.0,,<2`, `>=1.0, ,<2`, `>=1.0,,`)에도 참이 되어 잘못된 specifier를 통과시켰습니다.

수정된 코드는:
1. `stripped.startswith(",")` — 선두에 콤마가 있는 경우 (예: `,>=1.0`)
2. `",," in stripped.replace(" ", "")` — 공백을 제외한 연속 콤마가 있는 경우 (예: `>=1.0,,<2`, `>=1.0, ,<2`, `>=1.0,,`)

를 명시적으로 감지하여 `None`을 반환하게 했습니다. 이렇게 하면 해당 케이스들이 `_try_parse_specifier_set`에서 거부되고, 파서의 일반 경로로 넘어가 `ParserSyntaxError` → `InvalidRequirement` 예외가 발생하게 됩니다.