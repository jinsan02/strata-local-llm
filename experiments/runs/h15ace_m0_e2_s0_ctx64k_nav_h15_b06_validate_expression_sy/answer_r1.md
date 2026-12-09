수정 내용을 요약하면:

`src/packaging/licenses/__init__.py`의 `_validate_expression_syntax` 함수에서 괄호 중첩 깊이 제한 체크 조건을 `parenthesis_depth > _MAX_PARENTHESIS_DEPTH`에서 `parenthesis_depth >= _MAX_PARENTHESIS_DEPTH`로 변경했습니다.

기존에는 depth가 200일 때 `200 > 200`이 False로 평가되어 201번째 `(`도 허용되었고, 이후 모든 괄호가 닫히면 예외가 발생하지 않아 테스트가 실패했습니다. 이제 depth가 200에 도달하면 즉시 break하여 `InvalidLicenseExpression`을 발생시키므로, depth=200은 허용되고 depth=201은 예외를 던지는 테스트 기대값과 일치합니다.