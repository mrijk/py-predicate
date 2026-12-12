"""Call a function with generated arguments and check what it returns."""

from collections.abc import AsyncIterable, AsyncIterator, Callable, Iterator, Sequence
from typing import Annotated, Any, Final

from more_itertools import take

from predicate.ge_predicate import ge_p
from predicate.result import unwrap
from predicate.spec.exercise.arguments import call_args, capture_old, generate_values
from predicate.spec.exercise.item import ExerciseItem
from predicate.spec.exercise.verification import check_exception, verified_result, yield_predicate
from predicate.spec.signatures import resolved_signature
from predicate.spec.spec import Spec

# ponytail: an item limit only. A generator that never yields hangs, like any exercised function that never returns
GENERATOR_ITEMS: Final = 100
"""How many items exercise takes from a (async) generator function's result: enough to run its body (#380)."""


async def take_async[T](values: AsyncIterable[T], n: Annotated[int, ge_p(0)]) -> Sequence[T]:
    """Return the first n items of an async iterable, like take()."""
    items: list[T] = []
    iterator = aiter(values)
    while len(items) < n:  # checked before pulling an item, so n == 0 doesn't consume an endless iterable
        try:
            items.append(await anext(iterator))
        except StopAsyncIteration:
            break
    return items


def run_exercise(f: Callable[..., Any], target: Callable[..., Any], spec: Spec, n: int) -> Iterator[ExerciseItem]:
    """Call f with n generated inputs and check each result; target is what carries f's signature."""
    return_p, values = generate_values(spec, n)
    sig = resolved_signature(target)
    item_p = yield_predicate(target)

    for value in values:
        args, kwargs = call_args(sig, value)
        old = capture_old(spec, value)
        try:
            result = f(*args, **kwargs)
            # A generator's body only runs when it's iterated, so take its items here (#380)
            items = take(GENERATOR_ITEMS, result) if item_p is not None else None
        except Exception as exc:
            yield tuple(value.values()), unwrap(check_exception(spec, value, exc))
        else:
            yield tuple(value.values()), verified_result(spec, return_p, item_p, value, sig, old, result, items)


async def async_run_exercise(
    f: Callable[..., Any], target: Callable[..., Any], spec: Spec, n: int
) -> AsyncIterator[ExerciseItem]:
    """Call f like run_exercise does, for an async f."""
    return_p, values = generate_values(spec, n)
    sig = resolved_signature(target)
    item_p = yield_predicate(target)

    for value in values:
        args, kwargs = call_args(sig, value)
        old = capture_old(spec, value)
        try:
            if item_p is None:
                result = await f(*args, **kwargs)
                items = None
            else:
                # An async generator function isn't awaited: its items are taken, which runs its body (#380)
                result = f(*args, **kwargs)
                items = await take_async(result, GENERATOR_ITEMS)
        except Exception as exc:
            yield tuple(value.values()), unwrap(check_exception(spec, value, exc))
        else:
            yield tuple(value.values()), verified_result(spec, return_p, item_p, value, sig, old, result, items)
