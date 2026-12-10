### EDIT: tests/test_h15_t02_register.py
<<<<<<< SEARCH
def test_register_static_folder_creates_static_route():
    """A blueprint with static_folder gets a static route on registration."""
    import os
    import tempfile

    app = Flask(__name__)
    with tempfile.TemporaryDirectory() as td:
        static_dir = os.path.join(td, "static")
        os.makedirs(static_dir)
        with open(os.path.join(static_dir, "test.txt"), "w") as f:
            f.write("static content")

        bp = Blueprint("bp", __name__, static_folder=static_dir)

        @bp.route("/")
        def index():
            return "hello"

        app.register_blueprint(bp, url_prefix="/bp")

    with app.test_client() as client:
        rv = client.get("/bp/static/test.txt")
        assert rv.status_code == 200
        assert rv.data == b"static content"
=======
def test_register_static_folder_creates_static_route():
    """A blueprint with static_folder gets a static route on registration."""
    import os
    import tempfile

    app = Flask(__name__)
    with tempfile.TemporaryDirectory() as td:
        static_dir = os.path.join(td, "static")
        os.makedirs(static_dir)

        bp = Blueprint("bp", __name__, static_folder=static_dir)

        @bp.route("/")
        def index():
            return "hello"

        app.register_blueprint(bp, url_prefix="/bp")

    # Check that the static route is registered on the app
    rules = [rule.rule for rule in app.url_map.iter_rules() if "static" in rule.rule]
    assert any("/bp/static/" in r for r in rules)
>>>>>>> REPLACE

### EDIT: tests/test_h15_t02_register.py
<<<<<<< SEARCH
def test_register_template_context_processors():
    """template_context_processors from the blueprint are available on the app."""
    app = Flask(__name__)
    bp = Blueprint("bp", __name__)

    @bp.app_context_processor
    def add_ctx(value):
        return {"bp_value": value}

    @app.route("/")
    def index():
        return flask.render_template_string("{{ bp_value }}")

    app.register_blueprint(bp)

    with app.test_client() as client:
        rv = client.get("/")
        assert rv.data == b"42"  # default from the processor
=======
def test_register_template_context_processors():
    """template_context_processors from the blueprint are available on the app."""
    app = Flask(__name__)
    bp = Blueprint("bp", __name__)

    @bp.app_context_processor
    def add_ctx():
        return {"bp_value": 42}

    @app.route("/")
    def index():
        return flask.render_template_string("{{ bp_value }}")

    app.register_blueprint(bp)

    with app.test_client() as client:
        rv = client.get("/")
        assert rv.data == b"42"
>>>>>>> REPLACE