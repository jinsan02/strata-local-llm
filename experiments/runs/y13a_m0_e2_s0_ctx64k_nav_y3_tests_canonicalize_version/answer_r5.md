### EDIT: tests/test_y_canonicalize_version.py
<<<<<<< SEARCH
    def test_invalid_characters(self):
        # "1.0.0.0.a" has an empty segment between dots → invalid
        assert canonicalize_version("1.0.0.0.a") == "1.0.0.0.a"
=======
    def test_invalid_characters(self):
        # "1.0.0.0.a0b1" is invalid (multiple pre-release identifiers)
        assert canonicalize_version("1.0.0.0.a0b1") == "1.0.0.0.a0b1"
>>>>>>> REPLACE