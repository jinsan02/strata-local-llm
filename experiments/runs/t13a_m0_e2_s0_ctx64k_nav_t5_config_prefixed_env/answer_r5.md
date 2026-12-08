<tool_call>
<function=edit_file>
<parameter=path>
tests/test_t5_config_prefixed_env.py
</parameter>
<parameter=old_string>
    def test_nested_with_existing_non_dict(self, monkeypatch):
        """If an intermediate key exists but is not a dict, it is overwritten with a dict."""
        monkeypatch.setattr("os.environ", {"FLASK_A__B": "nested"})
        cfg = Config(".")
        cfg["A"] = "string_value"
        cfg.from_prefixed_env()
        assert cfg["A"]["B"] == "nested"

    def test_json_string_quoted(self, monkeypatch):
</parameter>
<parameter=new_string>
    def test_json_string_quoted(self, monkeypatch):
</parameter>
</function>
</tool_call>