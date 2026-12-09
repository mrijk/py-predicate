"""Call a function with generated arguments and check what it returns."""

import inspect
from collections.abc import AsyncIterable, AsyncIterator, Callable, Iterable, Iterator, Mapping, Sequence
from inspect import Parameter, Signature
from itertools import islice, repeat, takewhile
from typing import Annotated, Any, Final, get_args

from more_itertools import take

from predicate.all_predicate import all_p
from predicate.always_true_predicate import always_true_p
from predicate.dict_of_predicate import is_dict_of_p
from predicate.explain import explain
from predicate.ge_predicate import ge_p
from predicate.generator.generate_true import generate_true
from predicate.predicate import Predicate
from predicate.result import Error, Ok, Result, unwrap
from predicate.spec.annotation_predicates import annotation_to_predicate
from predicate.spec.signatures import resolved_signature
from predicate.spec.spec import ExerciseItem, InvalidSpecError, Spec, SpecViolationError
from predicate.spec.spec_checking import ret_name
from predicate.spec.type_vars import type_var_failure

_positional_kinds = (Parameter.POSITIONAL_ONLY, Parameter.POSITIONAL_OR_KEYWORD, Parameter.VAR_POSITIONAL)


def _positional_values(param: Parameter, arg: Any) -> Iterator[Any]:
    yield from arg if param.kind == Parameter.VAR_POSITIONAL else [arg]


def _keyword_items(param: Parameter, arg: Any) -> Iterator[tuple[str, Any]]:
    yield from arg.items() if param.kind == Parameter.VAR_KEYWORD else [(param.name, arg)]


def call_args(sig: Signature, value: Mapping[str, Any]) -> tuple[list[Any], dict[str, Any]]:
    # Leading parameters go positionally (in signature order) so *args and positional-only parameters bind correctly
    positional = list(
        takewhile(lambda param: param.name in value and param.kind in _positional_kinds, sig.parameters.values())
    )
    keyword = [param for param in list(sig.parameters.values())[len(positional) :] if param.name in value]
    args = [arg for param in positional for arg in _positional_values(param, value[param.name])]
    kwargs = dict(item for param in keyword for item in _keyword_items(param, value[param.name]))
    return args, kwargs


def _generate_with_pre_condition[T](
    candidates: Iterable[T], *, pre: Callable[..., bool], n: int
) -> Result[list[T], InvalidSpecError]:
    max_attempts = 100 * n
    filtered_candidates = (value for value in islice(candidates, max_attempts) if pre(**value))  # type: ignore[arg-type]
    values = take(n, filtered_candidates)
    if len(values) < n:
        return Error(InvalidSpecError(f"Could not generate values satisfying pre after {max_attempts} attempts"))
    return Ok(values)


def generate_values(spec: Spec, n: Annotated[int, ge_p(0)]) -> tuple[Any, ...]:
    parameters = spec["args"]
    return_p = spec.get("ret", always_true_p)  # ret is optional: without one any result will do
    if predicates := tuple(parameters.items()):
        candidates = generate_true(is_dict_of_p(*predicates))
        if pre := spec.get("pre"):
            values = unwrap(_generate_with_pre_condition(candidates, pre=pre, n=n))
        else:
            values = take(n, candidates)
    else:
        values = take(n, repeat({}))
    return return_p, values


def capture_old(spec: Spec, value: Mapping[str, Any]) -> Mapping[str, Any]:
    """Capture the spec's snapshots of the argument values, to be taken before the call (#238).

    An argument that isn't generated (e.g. a parameter left to its default) has nothing to snapshot.
    """
    return {name: capture(value[name]) for name, capture in spec.get("snapshot", {}).items() if name in value}


def _violation(message: object) -> Result[None, SpecViolationError]:
    return Error(SpecViolationError(f"Not conform spec: {message}"))


def verify_result(
    spec: Spec,
    return_p: Predicate[Any],
    value: Mapping[str, Any],
    result: Any,
    sig: Signature | None = None,
    old: Mapping[str, Any] | None = None,
) -> Result[None, SpecViolationError]:
    if not return_p(result):
        return _violation(explain(return_p, result))

    if sig is not None and (reason := type_var_failure(sig, value, result)):
        return _violation(reason)

    extra = {"old": old or {}} if spec.get("snapshot") else {}

    # Merged rather than spread into the call: a parameter named like the return value or old would be a duplicate
    # keyword. check_signature_against_spec rejects such a spec, so with a checked spec the merge changes nothing
    if (fn := spec.get("fn")) and not fn(**{**value, ret_name(spec): result, **extra}):
        return _violation(f"fn constraint failed for inputs {value} -> {result}")

    if fn_p := spec.get("fn_p"):
        fn_p_result = fn_p(**{**value, **extra})
        if not fn_p_result(result):
            return _violation(explain(fn_p_result, result))
    return Ok(None)


# ponytail: an item limit only. A generator that never yields hangs, like any exercised function that never returns
GENERATOR_ITEMS: Final = 100


"""How many items exercise takes from a (async) generator function's result: enough to run its body (#380)."""


def yield_predicate(f: Callable[..., Any]) -> Predicate[Any] | None:
    """Return the predicate for the items a (async) generator function yields, or None for any other function.

    T from Iterator[T], Iterable[T], Generator[T, S, R], AsyncIterator[T], ...; without a T, any item is fine.
    """
    if not (inspect.isgeneratorfunction(f) or inspect.isasyncgenfunction(f)):
        return None
    args = get_args(resolved_signature(f).return_annotation)
    return annotation_to_predicate(args[0]) if args else always_true_p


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


def verify_items[T](
    item_p: Predicate[Any], value: Mapping[str, Any], items: Sequence[T]
) -> Result[None, SpecViolationError]:
    """Check the items a generator function yielded for the inputs in value."""
    items_p = all_p(item_p)
    if not items_p(items):
        return _violation(f"yielded {explain(items_p, items)} for inputs {value}")
    return Ok(None)


def verified_result(
    spec: Spec,
    return_p: Predicate[Any],
    item_p: Predicate[Any] | None,
    value: Mapping[str, Any],
    sig: Signature,
    old: Mapping[str, Any],
    result: Any,
    items: Sequence[Any] | None,
) -> Any:
    """Check an exercised call's result (or the items of a generator's) against the spec, and return what to yield."""
    unwrap(verify_result(spec, return_p, value, result, sig, old))
    if item_p is None or items is None:
        return result
    unwrap(verify_items(item_p, value, items))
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


def check_exception(spec: Spec, value: Mapping[str, Any], exc: Exception) -> Result[Exception, Exception]:
    expected = spec.get("raises")
    if not expected:
        return Error(exc)
    if not isinstance(exc, expected):
        violation = SpecViolationError(
            f"Not conform spec: unexpected exception {type(exc).__name__} for inputs {value}"
        )
        violation.__cause__ = exc
        return Error(violation)
    return Ok(exc)
