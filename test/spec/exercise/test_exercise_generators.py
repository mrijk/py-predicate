import itertools
from collections.abc import AsyncIterator, Generator, Iterator

import pytest

from predicate import all_p, is_int_p
from predicate.spec.exercise import exercise
from predicate.spec.exercise.runner import GENERATOR_ITEMS
from predicate.spec.spec import Spec, SpecViolationError


async def test_exercise_generator_function_items(collect_all):
    # #380: a generator function's body used to never run, since its result wasn't iterated
    def countdown(n: int) -> Iterator[int]:
        while n > 0:
            yield n
            n -= 1

    [((n,), result)] = await collect_all(exercise(countdown, n=1))

    assert result == list(range(n, 0, -1))


def _yields_wrong_item(n: int) -> Iterator[int]:
    yield "not an int"  # type: ignore[misc]  # the wrong item type is the point


async def _async_yields_wrong_item(n: int) -> AsyncIterator[int]:
    yield "not an int"  # type: ignore[misc]  # the wrong item type is the point


@pytest.mark.parametrize(
    "wrong", [pytest.param(_yields_wrong_item, id="sync"), pytest.param(_async_yields_wrong_item, id="async")]
)
async def test_exercise_generator_function_wrong_items(wrong, collect_all):
    with pytest.raises(SpecViolationError, match="yielded"):
        await collect_all(exercise(wrong, n=1))


def _yields_then_fails(n: int) -> Iterator[int]:
    yield 1
    raise ValueError("fails while iterating")


async def test_exercise_generator_function_raises_while_iterating(collect_all):
    with pytest.raises(ValueError, match="fails while iterating"):
        await collect_all(exercise(_yields_then_fails, n=1))


async def test_exercise_generator_function_expected_exception(collect_all):
    spec: Spec = {"args": {"n": is_int_p}, "ret": all_p(is_int_p), "raises": ValueError}

    [(_, error)] = await collect_all(exercise(_yields_then_fails, spec=spec, n=1))

    assert type(error) is ValueError


async def test_exercise_generator_function_infinite(collect_all):
    def endless(start: int) -> Iterator[int]:
        yield from itertools.count(start)

    [((start,), result)] = await collect_all(exercise(endless, n=1))

    assert result == list(range(start, start + GENERATOR_ITEMS))


async def test_exercise_generator_with_send_and_return_types(collect_all):
    def echo() -> Generator[int, str, bool]:
        received = yield 1
        return received == "stop"

    [(_, result)] = await collect_all(exercise(echo, n=1))

    assert result == [1]
