"""Hypothesis integration for Specs: generate arguments for, and property-test, a function against its Spec."""

import inspect
from collections.abc import Callable, Mapping
from functools import partial
from types import FunctionType
from typing import Any

from hypothesis import given
from hypothesis import strategies as st
from hypothesis.strategies import SearchStrategy

from predicate.helpers import callable_name
from predicate.integrations.hypothesis.strategies import from_predicate
from predicate.is_async_predicate import is_async_p
from predicate.result import Error, Ok, Result, unwrap
from predicate.spec.exercise.arguments import call_args
from predicate.spec.exercise.function import get_spec_from_function_annotation
from predicate.spec.exercise.verification import check_exception, verify_result, yield_predicate
from predicate.spec.signatures import resolved_signature
from predicate.spec.spec import Spec, SpecResult
from predicate.spec.spec_checking import check_signature_against_spec


def from_spec(f: Callable[..., object], spec: Spec | None = None) -> SearchStrategy[dict[str, Any]]:
    """Return a strategy of argument dicts ({parameter: value}) that satisfy the spec's arg predicates and pre."""
    return _arguments(unwrap(_resolve(f, spec)))


def given_spec(f: Callable[..., object], spec: Spec | None = None) -> Callable[[], None]:
    """Return a Hypothesis test that calls f with generated arguments and verifies the results against its spec.

    Checks the same things as exercise (ret, fn, fn_p and raises), but with Hypothesis' shrinking and replay:
    test_f = given_spec(f, spec)
    """
    unwrap(_check_supported(f))
    spec = unwrap(_resolve(f, spec))
    sig = resolved_signature(f)

    def verify(
        value: dict[str, Any],
    ) -> Result[None, Any]:  # Result is invariant: the error is the raised exception or a SpecViolationError
        args, kwargs = call_args(sig, value)
        try:
            result = f(*args, **kwargs)
        except Exception as exc:
            # Ok only when the spec expects this exception
            return check_exception(spec, value, exc).and_then(lambda _: Ok(None))
        return verify_result(spec, spec["ret"], value, result, sig)

    def check(value: dict[str, Any]) -> None:
        unwrap(verify(value))  # Hypothesis reports a failure by an exception, so raise here

    check.__name__ = f"check_{callable_name(f)}"
    return given(_arguments(spec))(check)


def _resolve(f: Callable[..., Any], spec: Spec | None) -> SpecResult:
    return check_signature_against_spec(f, spec) if spec else get_spec_from_function_annotation(f)


def _arguments(spec: Spec) -> SearchStrategy[dict[str, Any]]:
    arguments = st.fixed_dictionaries({name: from_predicate(p) for name, p in spec["args"].items()})
    if (pre := spec.get("pre")) is None:
        return arguments

    def satisfies_pre(value: Mapping[str, Any]) -> bool:
        return bool(pre(**value))

    return arguments.filter(satisfies_pre)


def _check_supported(f: Callable[..., Any]) -> Result[None, NotImplementedError]:
    # ponytail: plain sync functions only; add async, generators and classes (exercise_class) when needed
    if not isinstance(f, FunctionType | partial):
        return Error(NotImplementedError("given_spec only supports functions for now, not classes or callable objects"))
    if is_async_p(f) or inspect.isasyncgenfunction(f) or yield_predicate(f) is not None:
        return Error(NotImplementedError("given_spec doesn't support async functions or generators yet"))
    return Ok(None)
