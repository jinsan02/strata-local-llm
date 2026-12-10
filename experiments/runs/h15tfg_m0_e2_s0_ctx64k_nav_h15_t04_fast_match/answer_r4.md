<tool_call>
<function=edit_file>
<parameter=new_string>
    def test_less_than_same_release_dev(self) -> None:
        # <V.dev0 is < V.dev0 in key comparison
        assert _fast_match(Specifier("<1.0.dev0"), Version("1.0.dev0")) is False
        assert _fast_match(Specifier("<1.0.dev0"), Version("1.0.dev1")) is False
        assert _fast_match(Specifier("<1.0.dev0"), Version("1.0.dev2")) is False
        # dev-1 is invalid PEP 440, but if parsed as dev1 it's still >=
        # We test a valid lower dev version
        assert _fast_match(Specifier("<1.0.dev2"), Version("1.0.dev1")) is True

    def test_less_than_same_release_pre(self) -> None:
        # <V.pre uses key comparison when spec has pre
        assert _fast_match(Specifier("<1.0a1"), Version("1.0a0")) is True
        assert _fast_match(Specifier("<1.0a1"), Version("1.0a1")) is False
        assert _fast_match(Specifier("<1.0a1"), Version("1.0a2")) is False
        assert _fast_match(Specifier("<1.0a1"), Version("1.0b0")) is False
</parameter>
<parameter=old_string>
    def test_less_than_same_release_dev(self) -> None:
        # <V.dev0 is < V.dev0 in key comparison
        assert _fast_match(Specifier("<1.0.dev0"), Version("1.0.dev0")) is False
        assert _fast_match(Specifier("<1.0.dev0"), Version("1.0.dev1")) is False
        assert _fast_match(Specifier("<1.0.dev0"), Version("1.0.dev-1")) is True

    def test_less_than_same_release_pre(self) -> None:
        # <V.pre uses key comparison when spec has pre
        assert _fast_match(Specifier("<1.0a1"), Version("1.0a0")) is True
        assert _fast_match(Specifier("<1.0a1"), Version("1.0a1")) is False
        assert _fast_match(Specifier("<1.0a1"), Version("1.0a2")) is False
        assert _fast_match(Specifier("<1.0a1"), Version("1.0b0")) is False
</parameter>
<parameter=path>
tests/test_h15_t04_fast_match.py
</parameter>
</function>
</tool_call>