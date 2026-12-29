from collections.abc import AsyncIterator, Generator, Iterator

import pytest

from predicate.spec.instrument import function as function_module
from predicate.spec.instrument import instrument
from predicate.spec.spec import SpecViolationError


@instrument
def good_gen(n) -> Iterator[int]:
    yield from range(n)


@instrument
def bad_gen(n) -> Iterator[int]:
    yield "a"


@instrument
def bad_generator(n) -> Generator[int, None, None]:
    yield "a"


@instrument
async def bad_async_gen(n) -> AsyncIterator[int]:
    yield "a"


def test_good_gen():
    assert list(good_gen(3)) == [0, 1, 2]


def test_bad_gen():
    with pytest.raises(SpecViolationError, match="Yield predicate"):
        list(bad_gen(1))


def test_bad_generator():
    with pytest.raises(SpecViolationError, match="Yield predicate"):
        list(bad_generator(1))


async def test_bad_async_gen():
    with pytest.raises(SpecViolationError, match="Yield predicate"):
        [x async for x in bad_async_gen(1)]


def count_item_predicate_calls(monkeypatch):
    calls = []
    original = function_module.item_predicate
    monkeypatch.setattr(function_module, "item_predicate", lambda sig: calls.append(sig) or original(sig))
    return calls


def test_item_predicate_not_built_for_plain_function(monkeypatch):
    calls = count_item_predicate_calls(monkeypatch)

    @instrument
    def g(x: int) -> list[int]:
        return [x]

    for _ in range(3):
        g(1)

    assert len(calls) == 0


def test_item_predicate_built_once_for_generator(monkeypatch):
    calls = count_item_predicate_calls(monkeypatch)

    @instrument
    def g(x: int) -> Iterator[int]:
        yield x

    for _ in range(3):
        list(g(1))

    assert len(calls) == 1
