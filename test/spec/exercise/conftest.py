from collections.abc import AsyncIterator

import pytest


@pytest.fixture
def collect_all():
    """Collect what exercise gives: an iterator for a sync callable, an async iterator for an async one."""

    async def collect_all(items):
        if isinstance(items, AsyncIterator):
            return [item async for item in items]
        return list(items)

    return collect_all
