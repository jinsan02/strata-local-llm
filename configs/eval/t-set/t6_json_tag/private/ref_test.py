from datetime import datetime, timezone
from uuid import UUID

import pytest
from markupsafe import Markup

from flask.json.tag import JSONTag, TaggedJSONSerializer


@pytest.mark.parametrize(
    "data",
    [
        {" t": (1, 2, 3)},
        {"a": 1},
        (1, 2, 3),
        [(1, 2), 3],
        b"\xff\x00",
        Markup("<b>x</b>"),
        UUID("12345678-1234-5678-1234-567812345678"),
        datetime(2020, 1, 2, 3, 4, 5, tzinfo=timezone.utc),
        {"x": [b"a", (1,)]},
    ],
)
def test_roundtrip(data):
    s = TaggedJSONSerializer()
    out = s.loads(s.dumps(data))
    assert out == data
    assert type(out) is type(data)


def test_dumps_exact():
    s = TaggedJSONSerializer()
    assert s.dumps({"a": (1, 2)}) == '{"a":{" t":[1,2]}}'
    assert s.dumps(b"hi") == '{" b":"aGk="}'
    assert s.dumps(UUID(int=1)) == '{" u":"00000000000000000000000000000001"}'
    assert s.dumps({"a": 1}) == '{"a":1}'
    assert s.dumps({" t": 1}) == '{" di":{" t__":1}}'


def test_register_force_and_index():
    class TagSet(JSONTag):
        key = " t"

        def check(self, value):
            return isinstance(value, frozenset)

        def to_json(self, value):
            return sorted(value)

        def to_python(self, value):
            return frozenset(value)

    s = TaggedJSONSerializer()
    with pytest.raises(KeyError):
        s.register(TagSet)
    s.register(TagSet, force=True, index=0)
    assert s.order[0].__class__ is TagSet
    assert s.tags[" t"].__class__ is TagSet
