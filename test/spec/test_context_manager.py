import contextlib
import functools
from collections.abc import Iterator

from more_itertools import take

from predicate import exercise, instrument


@contextlib.contextmanager
def ctx() -> Iterator[int]:
    yield 1


def test_exercise_context_manager():
    assert len(take(1, exercise(ctx))) == 1


def test_instrument_context_manager():
    @instrument
    @contextlib.contextmanager
    def ctx2() -> Iterator[int]:
        yield 1

    with ctx2() as value:
        assert value == 1


@functools.singledispatch
def dispatched(x: int) -> Iterator[int]:
    yield x


def test_exercise_singledispatch_generator_is_not_a_context_manager():
    # #456: singledispatch sets __wrapped__ too
    assert len(take(1, exercise(dispatched))) == 1


def test_exercise_wraps_generator_is_not_a_context_manager():
    def wrapped(x: int) -> Iterator[int]:
        yield x

    @functools.wraps(wrapped)
    def wrapper(*args, **kwargs):
        return wrapped(*args, **kwargs)

    assert len(take(1, exercise(wrapper))) == 1
