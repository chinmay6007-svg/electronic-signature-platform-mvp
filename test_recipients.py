import pytest
from app import valid_people

@pytest.mark.parametrize("people,ok", [
    ([("A", "a@x.com")], True),
    ([], False),
    ([("A", "not-an-email")], False),
    ([("", "a@x.com")], False),
    ([("A", "a@x.com"), ("B", "A@x.com")], False),
    ([("A", f"{i}@x.com") for i in range(21)], False),
])
def test_valid_people(people, ok):
    assert valid_people(people) is ok
