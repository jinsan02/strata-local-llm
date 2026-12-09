`src/flask/blueprints.py`의 `add_app_template_test` 메서드에서 템플릿 테스트 이름이 `None`일 때 함수명을 사용하지 않고 `None`으로 등록되던 버그를 수정했습니다. `and` 연산자를 `or` 연산자로 변경하여 `name`이 제공되지 않으면 `f.__name__`을 키로 사용하도록 했습니다.

### EDIT: src/flask/blueprints.py
<<<<<<< SEARCH
        def register_template(state: BlueprintSetupState) -> None:
            state.app.jinja_env.tests[name and f.__name__] = f
=======
        def register_template(state: BlueprintSetupState) -> None:
            state.app.jinja_env.tests[name or f.__name__] = f
>>>>>>> REPLACE