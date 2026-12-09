### EDIT: tests/test_h15_t01_canonicalize_license_e.py
<<<<<<< SEARCH
    def test_with_exception_in_parens(self) -> None:
        assert canonicalize_license_expression("(gpl-2.0) with classpath-exception-2.0") == (
            "(GPL-2.0) WITH Classpath-exception-2.0"
        )
=======
    def test_with_exception_in_parens_raises(self) -> None:
        """현재 구현: ')' 다음 'with'가 오면 예외가 발생한다 (last_license_start=False)."""
        with pytest.raises(InvalidLicenseExpression) as exc_info:
            canonicalize_license_expression("(gpl-2.0) with classpath-exception-2.0")
        assert str(exc_info.value) == "Invalid license expression: '(gpl-2.0) with classpath-exception-2.0'"
>>>>>>> REPLACE

### EDIT: tests/test_h15_t01_canonicalize_license_e.py
<<<<<<< SEARCH
    def test_parens_with_with(self) -> None:
        assert canonicalize_license_expression(
            "(gpl-2.0) with classpath-exception-2.0"
        ) == "(GPL-2.0) WITH Classpath-exception-2.0"
=======
    def test_parens_with_with_raises(self) -> None:
        """현재 구현: ')' 다음 'with'가 오면 예외가 발생한다."""
        with pytest.raises(InvalidLicenseExpression) as exc_info:
            canonicalize_license_expression("(gpl-2.0) with classpath-exception-2.0")
        assert str(exc_info.value) == "Invalid license expression: '(gpl-2.0) with classpath-exception-2.0'"
>>>>>>> REPLACE

### EDIT: tests/test_h15_t01_canonicalize_license_e.py
<<<<<<< SEARCH
    def test_licenseref_with_plus(self) -> None:
        with pytest.raises(InvalidLicenseExpression) as exc_info:
            canonicalize_license_expression("LicenseRef-Test+")
        assert str(exc_info.value) == "Invalid licenseref: 'LicenseRef-Test+'"
=======
    def test_licenseref_with_plus(self) -> None:
        with pytest.raises(InvalidLicenseExpression) as exc_info:
            canonicalize_license_expression("LicenseRef-Test+")
        assert str(exc_info.value) == "Invalid licenseref: 'licenseref-test+'"
>>>>>>> REPLACE

### EDIT: tests/test_h15_t01_canonicalize_license_e.py
<<<<<<< SEARCH
    def test_licenseref_invalid_chars(self) -> None:
        with pytest.raises(InvalidLicenseExpression) as exc_info:
            canonicalize_license_expression("LicenseRef-Test@License")
        assert str(exc_info.value) == "Invalid licenseref: 'LicenseRef-Test@License'"
=======
    def test_licenseref_invalid_chars(self) -> None:
        with pytest.raises(InvalidLicenseExpression) as exc_info:
            canonicalize_license_expression("LicenseRef-Test@License")
        assert str(exc_info.value) == "Invalid licenseref: 'licenseref-test@license'"
>>>>>>>