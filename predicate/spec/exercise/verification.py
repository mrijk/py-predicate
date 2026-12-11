"""Check what an exercised function returned, yielded or raised against its spec."""

import inspect
from collections.abc import Callable, Mapping, Sequence
from inspect import Signature
from typing import Any, get_args

from predicate.all_predicate import all_p
from predicate.always_true_predicate import always_true_p
from predicate.explain import explain
from predicate.predicate import Predicate
from predicate.result import Error, Ok, Result, unwrap
from predicate.spec.annotation_predicates import annotation_to_predicate
from predicate.spec.signatures import resolved_signature
from predicate.spec.spec import Spec, SpecViolationError
from predicate.spec.spec_checking import ret_name
from predicate.spec.type_vars import type_var_failure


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


def yield_predicate(f: Callable[..., Any]) -> Predicate[Any] | None:
    """Return the predicate for the items a (async) generator function yields, or None for any other function.

    T from Iterator[T], Iterable[T], Generator[T, S, R], AsyncIterator[T], ...; without a T, any item is fine.
    """
    if not (inspect.isgeneratorfunction(f) or inspect.isasyncgenfunction(f)):
        return None
    args = get_args(resolved_signature(f).return_annotation)
    return annotation_to_predicate(args[0]) if args else always_true_p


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
