import contextlib
import functools
from collections.abc import Iterator

from predicate import instrument


@contextlib.contextmanager
def ctx() -> Iterator[int]:
    yield 1


def test_exercise_context_manager(exercised):
    assert len(exercised(ctx, n=1)) == 1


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


def test_exercise_singledispatch_generator_is_not_a_context_manager(exercised):
    # #456: singledispatch sets __wrapped__ too
    assert len(exercised(dispatched, n=1)) == 1


def test_exercise_wraps_generator_is_not_a_context_manager(exercised):
    def wrapped(x: int) -> Iterator[int]:
        yield x

    @functools.wraps(wrapped)
    def wrapper(*args, **kwargs):
        return wrapped(*args, **kwargs)

    assert len(exercised(wrapper, n=1)) == 1
