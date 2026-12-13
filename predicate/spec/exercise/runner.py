"""Call a function with generated arguments and check what it returns."""

from collections.abc import AsyncIterable, AsyncIterator, Callable, Iterable, Iterator, Sequence
from functools import partial
from inspect import Signature
from typing import Annotated, Any, Final

from more_itertools import take

from predicate.ge_predicate import ge_p
from predicate.predicate import Predicate
from predicate.result import Error, Ok, Result, unwrap
from predicate.spec.exercise.arguments import call_args, capture_old, generate_values
from predicate.spec.exercise.item import ExerciseItem
from predicate.spec.exercise.verification import check_exception, verified_result, yield_predicate
from predicate.spec.hints import resolved_signature
from predicate.spec.spec import Arguments, Spec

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


type Outcome = tuple[object, Sequence[object] | None]
"""What a call gave: its result and, for a (async) generator function, the items taken from it."""


def _call(
    f: Callable[..., Any], args: list[object], kwargs: dict[str, object], item_p: Predicate[Any] | None
) -> Result[Outcome, Exception]:
    try:
        result = f(*args, **kwargs)
        # A generator's body only runs when it's iterated, so take its items here (#380)
        items = take(GENERATOR_ITEMS, result) if item_p is not None else None
    except Exception as exc:
        return Error(exc)
    return Ok((result, items))


async def _call_async(
    f: Callable[..., Any], args: list[object], kwargs: dict[str, object], item_p: Predicate[Any] | None
) -> Result[Outcome, Exception]:
    try:
        if item_p is None:
            return Ok((await f(*args, **kwargs), None))
        # An async generator function isn't awaited: its items are taken, which runs its body (#380)
        result = f(*args, **kwargs)
        return Ok((result, await take_async(result, GENERATOR_ITEMS)))
    except Exception as exc:
        return Error(exc)


def _checked(
    spec: Spec,
    return_p: Predicate[Any],
    item_p: Predicate[Any] | None,
    sig: Signature,
    outcome: Result[Outcome, Exception],
    value: Arguments,
    old: Arguments,
) -> ExerciseItem:
    """Check what a call gave (or the exception it raised) against the spec, outside the try so a violation raises."""
    inputs = tuple(value.values())
    match outcome:
        case Ok((result, items)):
            return inputs, verified_result(spec, return_p, item_p, value, sig, old, result, items)
        case Error(exc):
            return inputs, unwrap(check_exception(spec, value, exc))


type Call = tuple[Arguments, list[object], dict[str, object], Arguments]
"""What one exercised call needs: the generated value, the positional and keyword arguments, the snapshots."""


def _calls(spec: Spec, sig: Signature, values: Iterable[Arguments]) -> Iterator[Call]:
    """Yield the calls for the generated values; a value's snapshots are taken just before its call (#238)."""
    return ((value, *call_args(sig, value), capture_old(spec, value)) for value in values)


type Check = Callable[[Result[Outcome, Exception], Arguments, Arguments], ExerciseItem]
"""Check an outcome against the spec, given the value it was called with and that value's snapshots."""


def _prepare(target: Callable[..., Any], spec: Spec, n: int) -> tuple[Iterator[Call], Predicate[Any] | None, Check]:
    """Return the calls to make, the predicate for a generator's items, and the check for each call's outcome."""
    return_p, values = generate_values(spec, n)
    sig = resolved_signature(target)
    item_p = yield_predicate(target)
    return _calls(spec, sig, values), item_p, partial(_checked, spec, return_p, item_p, sig)


def run_exercise(f: Callable[..., Any], target: Callable[..., Any], spec: Spec, n: int) -> Iterator[ExerciseItem]:
    """Call f with n generated inputs and check each result; target is what carries f's signature."""
    calls, item_p, check = _prepare(target, spec, n)

    for value, args, kwargs, old in calls:
        yield check(_call(f, args, kwargs, item_p), value, old)


async def async_run_exercise(
    f: Callable[..., Any], target: Callable[..., Any], spec: Spec, n: int
) -> AsyncIterator[ExerciseItem]:
    """Call f like run_exercise does, for an async f."""
    calls, item_p, check = _prepare(target, spec, n)

    for value, args, kwargs, old in calls:
        yield check(await _call_async(f, args, kwargs, item_p), value, old)
