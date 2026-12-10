### EDIT: tests/test_h15_t02_register.py
<<<<<<< SEARCH
def test_register_with_static_folder():
    import os
    import tempfile

    tmpdir = tempfile.mkdtemp()
    static_dir = os.path.join(tmpdir, "static")
    os.makedirs(static_dir)
    static_file = os.path.join(static_dir, "test.txt")
    with open(static_file, "w") as f:
        f.write("static content")

    app = Flask(__name__, static_folder=static_dir)
    bp = Blueprint("bp", __name__, static_folder=static_dir)

    @bp.route("/")
    def index():
        return "ok"

    app.register_blueprint(bp, url_prefix="/bp")
    with app.test_client() as c:
        rv = c.get("/bp/static/test.txt")
        assert rv.status_code == 200
        assert rv.data == b"static content"


def test_register_without_static_folder_no_static_route():
    app = Flask(__name__)
    bp = Blueprint("bp", __name__)

    @bp.route("/")
    def index():
        return "ok"

    app.register_blueprint(bp)
    with app.test_client() as c:
        rv = c.get("/bp/static/test.txt")
        assert rv.status_code == 404
=======
>>>>>>> REPLACE