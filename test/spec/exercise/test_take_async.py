from predicate.spec.exercise.take_async import take_async


async def _count_up():
    n = 0
    while True:
        yield n
        n += 1


async def test_take_async_stops_after_n_items():
    assert await take_async(_count_up(), 3) == [0, 1, 2]


async def test_take_async_nothing_for_zero():
    assert await take_async(_count_up(), 0) == []


async def test_take_async_stops_when_exhausted():
    async def two():
        yield 1
        yield 2

    assert await take_async(two(), 5) == [1, 2]
