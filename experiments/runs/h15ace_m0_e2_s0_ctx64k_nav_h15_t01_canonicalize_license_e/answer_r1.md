### EDIT: tests/test_h15_t01_canonicalize_license_e.py
<<<<<<< SEARCH
    def test_licenseref_invalid_char(self):
        """LicenseRef id with invalid characters (e.g. spaces, special chars)."""
        with pytest.raises(InvalidLicenseExpression, match="Invalid licenseref"):
            canonicalize_license_expression("LicenseRef-My License")
=======
    def test_licenseref_invalid_char(self):
        """LicenseRef id with invalid characters (e.g. special chars)."""
        with pytest.raises(InvalidLicenseExpression, match="Invalid licenseref"):
            canonicalize_license_expression("LicenseRef-My@License")
>>>>>>> REPLACE

`LicenseRef-My License`는 공백 때문에 두 토큰으로 분리되어 `Unknown license` 예외가 발생했었습니다. `@` 문자를 사용해 `license_ref_allowed` 정규식 검사를 통과하지 못하도록 고쳐, 실제 구현의 `Invalid licenseref` 예외를 정확히 검증하도록 수정했습니다.