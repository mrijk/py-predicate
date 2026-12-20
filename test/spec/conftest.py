from collections.abc import Iterator

import pytest

from predicate import exercise


@pytest.fixture
def exercised():
    def exercised(f, spec=None, n=5):
        items = exercise(f, spec, n)
        assert isinstance(items, Iterator)
        return list(items)

    return exercised
