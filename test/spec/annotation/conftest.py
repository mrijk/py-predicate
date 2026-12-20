from collections.abc import Iterator

import pytest

from predicate import exercise


@pytest.fixture
def exercised():
    def exercised(f, n=5):
        items = exercise(f, n=n)
        assert isinstance(items, Iterator)
        return list(items)

    return exercised
