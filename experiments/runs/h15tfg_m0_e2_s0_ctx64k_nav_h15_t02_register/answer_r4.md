<tool_call>
<function=edit_file>
<parameter=path>
tests/test_h15_t02_register.py
</parameter>
<parameter=old_string>
    def test_nested_blueprint_subdomain(self, app):
        """Nested blueprints correctly apply subdomains."""
        parent = flask.Blueprint("parent", __name__, subdomain="parent")
        child = flask.Blueprint("child", __name__, subdomain="child")

        @child.route("/test")
        def test():
            return "ok"

        parent.register_blueprint(child)
        app.register_blueprint(parent)

        with app.test_request_context():
            # The subdomain should be combined: child.parent
            assert flask.url_for("parent.child.test", _external=True, _subdomain="child.parent") == "http://child.parent.localhost/test"
</parameter>
<parameter=new_string>
    def test_nested_blueprint_subdomain(self, app):
        """Nested blueprints correctly apply subdomains."""
        parent = flask.Blueprint("parent", __name__, subdomain="parent")
        child = flask.Blueprint("child", __name__, subdomain="child")

        @child.route("/test")
        def test():
            return "ok"

        parent.register_blueprint(child)
        app.register_blueprint(parent)

        # The subdomain should be combined: child.parent
        rules = [r for r in app.url_map.iter_rules() if r.endpoint == "parent.child.test"]
        assert len(rules) == 1
        assert rules[0].subdomain == "child.parent"
</parameter>
</function>
</tool_call>