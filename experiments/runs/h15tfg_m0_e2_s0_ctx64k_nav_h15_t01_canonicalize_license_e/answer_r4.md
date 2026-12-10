### EDIT: tests/test_h15_t01_canonicalize_license_e.py
<<<<<<< SEARCH
    def test_licenseref_case_insensitive_key(self) -> None:
        """First occurrence's case is used for all variants."""
        # First occurrence sets the case
        assert canonicalize_license_expression("LicenseRef-FOO") == "LicenseRef-FOO"
        # Second call with different case uses the first occurrence's case
        assert canonicalize_license_expression("licenseref-foo") == "LicenseRef-FOO"
=======
    def test_licenseref_case_insensitive_key(self) -> None:
        """The key is lowercased for lookup, but the original case is preserved
        from the input. Each call is independent."""
        assert canonicalize_license_expression("licenseref-foo") == "LicenseRef-foo"
        assert canonicalize_license_expression("LicenseRef-FOO") == "LicenseRef-FOO"
>>>>>>> REPLACE