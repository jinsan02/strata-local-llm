`src/flask/blueprints.py`의 `add_app_template_test` 메서드에서 `name and f.__name__`을 `name or f.__name__`으로 수정했습니다.

`and` 연산자는 `name`이 `None`일 때 `None`을 반환하므로, 테스트 이름이 지정되지 않았을 때 tests 딕셔너리의 키가 `None`이 되어 실제 함수 이름(`f.__name__`)으로 등록되지 않았습니다. `or` 연산자는 `name`이 `None`일 때 `f.__name__`을 반환하므로, 테스트 이름이 지정되지 않으면 함수 이름을 키로 사용합니다. 이는 `add_app_template_filter`와 `add_app_template_global` 메서드의 기존 동작과 일치합니다.