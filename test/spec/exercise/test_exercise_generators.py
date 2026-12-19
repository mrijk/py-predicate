import itertools
from collections.abc import (
    Generator,
    Iterator,
)

import pytest

from predicate import (
    all_p,
    is_int_p,
)
from predicate.spec.exercise import exercise
from predicate.spec.exercise.runner import GENERATOR_ITEMS
from predicate.spec.spec import Spec, SpecViolationError


def test_exercise_generator_function_items():
    # #380: a generator function's body used to never run, since its result wasn't iterated
    def countdown(n: int) -> Iterator[int]:
        while n > 0:
            yield n
            n -= 1

    calls = list(exercise(countdown, n=5))

    assert all(result == list(range(args[0], 0, -1)) for args, result in calls)


def test_exercise_generator_function_wrong_items():
    def wrong(n: int) -> Iterator[int]:
        yield "not an int"  # type: ignore[misc]  # the wrong item type is the point

    with pytest.raises(SpecViolationError, match="yielded"):
        list(exercise(wrong, n=3))


def test_exercise_generator_function_raises_while_iterating():
    def broken(n: int) -> Iterator[int]:
        yield 1
        raise ValueError("fails while iterating")

    with pytest.raises(ValueError, match="fails while iterating"):
        list(exercise(broken, n=3))


def test_exercise_generator_function_expected_exception():
    def broken(n: int) -> Iterator[int]:
        yield 1
        raise ValueError("fails while iterating")

    spec: Spec = {"args": {"n": is_int_p}, "ret": all_p(is_int_p), "raises": ValueError}

    assert all(isinstance(result, ValueError) for _, result in exercise(broken, spec=spec, n=3))


def test_exercise_generator_function_infinite():
    def endless(start: int) -> Iterator[int]:
        yield from itertools.count(start)

    assert all(len(result) == GENERATOR_ITEMS for _, result in exercise(endless, n=3))


def test_exercise_generator_with_send_and_return_types():
    def echo() -> Generator[int, str, bool]:
        received = yield 1
        return received == "stop"

    assert [result for _, result in exercise(echo, n=2)] == [[1], [1]]
