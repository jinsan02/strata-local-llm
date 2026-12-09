### EDIT: tests/test_h15_t02_register.py
<<<<<<< SEARCH
def test_register_static_file(app):
    """Test that static file route is registered when has_static_folder is True."""
    import os
    import tempfile

    with tempfile.TemporaryDirectory() as tmpdir:
        # Create a static file
        static_path = os.path.join(tmpdir, "static")
        os.makedirs(static_path)
        static_file = os.path.join(static_path, "test.txt")
        with open(static_file, "w") as f:
            f.write("static content")

        bp = Blueprint("test", __name__, static_folder=static_path)

        app.register_blueprint(bp, url_prefix="/static_bp")
        assert "test.static" in app.view_functions

        with app.test_client() as client:
            rv = client.get("/static_bp/static/test.txt")
            assert rv.data == b"static content"
=======
def test_register_static_file(app):
    """Test that static file route is registered when has_static_folder is True."""
    import os
    import tempfile

    with tempfile.TemporaryDirectory() as tmpdir:
        # Create a static file
        static_path = os.path.join(tmpdir, "static")
        os.makedirs(static_path)
        static_file = os.path.join(static_path, "test.txt")
        with open(static_file, "w") as f:
            f.write("static content")

        bp = Blueprint("test", __name__, static_folder=static_path)

        app.register_blueprint(bp, url_prefix="/static_bp")
        assert "test.static" in app.view_functions

        with app.test_client() as client:
            rv = client.get("/static_bp/static/test.txt")
            assert rv.data == b"static content"
            rv.close()
>>>>>>> REPLACE

### EDIT: tests/test_h15_t02_register.py
<<<<<<< SEARCH
def test_register_nested_blueprint_static_folder(app):
    """Test nested blueprint with static folder."""
    import os
    import tempfile

    with tempfile.TemporaryDirectory() as tmpdir:
        static_path = os.path.join(tmpdir, "static")
        os.makedirs(static_path)
        static_file = os.path.join(static_path, "nested.txt")
        with open(static_file, "w") as f:
            f.write("nested static")

        parent = Blueprint("parent", __name__)
        child = Blueprint("child", __name__, static_folder=static_path)

        parent.register_blueprint(child)
        app.register_blueprint(parent, url_prefix="/parent")

        with app.test_client() as client:
            rv = client.get("/parent/child/static/nested.txt")
            assert rv.data == b"nested static"
=======
def test_register_nested_blueprint_static_folder(app):
    """Test nested blueprint with static folder."""
    import os
    import tempfile

    with tempfile.TemporaryDirectory() as tmpdir:
        static_path = os.path.join(tmpdir, "static")
        os.makedirs(static_path)
        static_file = os.path.join(static_path, "nested.txt")
        with open(static_file, "w") as f:
            f.write("nested static")

        parent = Blueprint("parent", __name__)
        child = Blueprint("child", __name__, static_folder=static_path)

        parent.register_blueprint(child)
        app.register_blueprint(parent, url_prefix="/parent")

        with app.test_client() as client:
            rv = client.get("/parent/child/static/nested.txt")
            assert rv.data == b"nested static"
            rv.close()
>>>>>>> REPLACE

### EDIT: tests/test_h15_t02_register.py
<<<<<<< SEARCH
def test_register_with_empty_url_prefix(app):
    """Test blueprint with empty string url_prefix."""
    bp = Blueprint("test", __name__)

    @bp.route("/page")
    def page():
        return "Page"

    app.register_blueprint(bp, url_prefix="")
    with app.test_client() as client:
        rv = client.get("/page")
        assert rv.data == b"Page"
=======
def test_register_with_empty_url_prefix(app):
    """Test blueprint with empty string url_prefix."""
    bp = Blueprint("test", __name__)

    @bp.route("/page")
    def page():
        return "Page"

    app.register_blueprint(bp, url_prefix="")
    with app.test_client() as client:
        rv = client.get("/page")
        assert rv.data == b"Page"
        rv.close()
>>>>>>> REPLACE

### EDIT: tests/test_h15_t02_register.py
<<<<<<< SEARCH
def test_register_record_once_called_once(app):
    """Test that record_once functions are called only on first registration."""
    bp = Blueprint("test", __name__)
    call_count = [0]

    @bp.record_once
    def record_once_func(state):
        call_count[0] += 1

    app.register_blueprint(bp)
    assert call_count[0] == 1

    # Register with different name - record_once should still be called once
    # because it's the same blueprint object
    app.register_blueprint(bp, name="other")
    assert call_count[0] == 1
=======
def test_register_record_once_called_once(app):
    """Test that record_once functions are called only on first registration."""
    bp = Blueprint("test", __name__)
    call_count = [0]

    @bp.record_once
    def record_once_func(state):
        call_count[0] += 1

    app.register_blueprint(bp)
    assert call_count[0] == 1

    # Register with different name - record_once should still be called once
    # because it's the same blueprint object (first_registration is False)
    app.register_blueprint(bp, name="other")
    assert call_count[0] == 1
>>>>>>> REPLACE

### EDIT: tests/test_h15_t02_register.py
<<<<<<< SEARCH
def test_register_first_registration_flag(app):
    """Test that first_registration is True on first registration."""
    bp = Blueprint("test", __name__)
    first_registrations = []

    @bp.record
    def capture(state):
        first_registrations.append(state.first_registration)

    app.register_blueprint(bp)
    assert first_registrations[0] is True

    # Register again with different name
    app.register_blueprint(bp, name="other")
    # first_registration checks if this blueprint object was registered before
    # Since it was, first_registration should be False
    assert first_registrations[1] is False
=======
def test_register_first_registration_flag(app):
    """Test that first_registration is True on first registration."""
    bp = Blueprint("test", __name__)
    first_registrations = []

    @bp.record
    def capture(state):
        first_registrations.append(state.first_registration)

    app.register_blueprint(bp)
    assert first_registrations[0] is True

    # Register again with different name
    app.register_blueprint(bp, name="other")
    # first_registration checks if this blueprint object was registered before
    # Since it was, first_registration should be False
    assert first_registrations[1] is False
>>>>>>> REPLACE

### EDIT: tests/test_h15_t02_register.py
<<<<<<< SEARCH
def test_register_blueprint_setup_state_first_bp_registration(app):
    """Test first_bp_registration flag logic."""
    bp = Blueprint("test", __name__)
    first_bp_regs = []

    @bp.record
    def capture(state):
        first_bp_regs.append(state.first_registration)

    # First blueprint registration
    app.register_blueprint(bp)
    assert first_bp_regs[0] is True

    # Register another blueprint
    bp2 = Blueprint("other", __name__)
    first_bp_regs.clear()

    @bp2.record
    def capture2(state):
        first_bp_regs.append(state.first_registration)

    app.register_blueprint(bp2)
    assert first_bp_regs[0] is False  # Already had a blueprint registered
=======
def test_register_blueprint_setup_state_first_bp_registration(app):
    """Test first_bp_registration flag logic."""
    bp = Blueprint("test", __name__)
    first_bp_regs = []

    @bp.record
    def capture(state):
        first_bp_regs.append(state.first_registration)

    # First blueprint registration
    app.register_blueprint(bp)
    assert first_bp_regs[0] is True

    # Register another blueprint
    bp2 = Blueprint("other", __name__)
    first_bp_regs.clear()

    @bp2.record
    def capture2(state):
        first_bp_regs.append(state.first_registration)

    app.register_blueprint(bp2)
    assert first_bp_regs[0] is False  # Already had a blueprint registered
>>>>>>> REPLACE

### EDIT: tests/test_h15_t02_register.py
<<<<<<< SEARCH
def test_register_cli_commands_cli_group_sentinel(app):
    """Test CLI commands with default cli_group (sentinel)."""
    bp = Blueprint("test", __name__)

    @bp.cli.command("grouped-cmd")
    def grouped_cmd():
        pass

    app.register_blueprint(bp)
    # With default cli_group, commands should be in a group named after the blueprint
    assert "test" in