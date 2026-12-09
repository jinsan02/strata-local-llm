수정 완료.

**원인:** `src/packaging/licenses/__init__.py`의 `_validate_expression_syntax` 함수에서 중첩 괄호 깊이 제한을 확인하는 조건이 `parenthesis_depth > _MAX_PARENTHESIS_DEPTH` (즉, `> 200`)로 되어 있었다. depth=201의 경우 201번째 `(`가 올 때 parenthesis_depth는 이미 200이고 `200 > 200`은 False이므로 조건을 통과해버려 예외가 발생하지 않았다.

**수정:** `>`를 `>=`로 변경하여 depth가 200에 도달하면 즉시 break하고 `InvalidLicenseExpression`을 raise하도록 했다.