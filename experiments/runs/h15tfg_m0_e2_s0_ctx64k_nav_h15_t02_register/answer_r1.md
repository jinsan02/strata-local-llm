<tool_call>
<function=edit_file>
<parameter=path>
tests/test_h15_t02_register.py
</parameter>
<parameter=old_string>
    def test_register_prefixes_endpoint_with_name_prefix(self, app):
        bp = flask.Blueprint("bp", __name__)

        @bp.route("/")
        def index():
            return "ok"

        app.register_blueprint(bp, name_prefix="admin.")
        assert "admin.bp.index" in app.view_functions
</parameter>
<parameter=new_string>
    def test_register_prefixes_endpoint_with_name_prefix(self, app):
        bp = flask.Blueprint("bp", __name__)

        @bp.route("/")
        def index():
            return "ok"

        app.register_blueprint(bp, name_prefix="admin")
        assert "admin.bp.index" in app.view_functions
</parameter>
</function>
</tool_call>