from collections.abc import Callable, Mapping
from functools import cache, partial
from inspect import isasyncgenfunction, isgeneratorfunction, unwrap
from typing import Any, cast

from more_itertools import consume, side_effect

from predicate.helpers import callable_name
from predicate.predicate import Predicate
from predicate.result import unwrap as unwrap_result
from predicate.spec.hints import is_context_manager_function
from predicate.spec.hints import resolved_signature as resolve_signature
from predicate.spec.instrument.checks import (
    OnError,
    check_args,
    check_constraints,
    check_exception,
    check_return_value,
    check_type_vars,
    checked_async_items,
    checked_items,
    default_on_error,
    item_predicate,
    report,
)
from predicate.spec.instrument.enrich import enrich_spec
from predicate.spec.instrument.wrappers import BeforeContext, make_wrapper, replace_in_module
from predicate.spec.spec import Spec


def is_instrumented(func: Callable[..., Any]) -> bool:
    return hasattr(func, "__spec__")


def instrument_function[**P, R](
    func: Callable[P, R], spec: Spec, on_error: OnError = default_on_error
) -> Callable[P, R]:
    # The wrapper is built with functools.wraps, so it takes and returns what func does; a type checker can't see that.
    # It is always a function, also for a callable object, so this promises the parameters and result, not func's type.
    return cast(Callable[P, R], _instrument_function(func, spec, on_error))


def _instrument_function(func: Callable[..., Any], spec: Spec, on_error: OnError) -> Callable[..., Any]:
    if is_instrumented(func):
        return func
    func = unwrap(func, stop=is_context_manager_function)
    func_name = callable_name(func)
    # resolved once, on first call, so forward references (e.g. the enclosing class) exist by then
    typed_signature = cache(lambda: resolve_signature(func))
    resolved_spec = cache(lambda: unwrap_result(enrich_spec(func, spec, typed_signature())))

    def _before(args: tuple[object, ...], kwargs: Mapping[str, object]) -> BeforeContext:
        bound = typed_signature().bind(*args, **kwargs)
        bound.apply_defaults()

        arguments = bound.arguments

        report(on_error, check_args(resolved_spec(), func_name, arguments))

        old = {name: capture(arguments[name]) for name, capture in resolved_spec().get("snapshot", {}).items()}

        return BeforeContext(arguments, old)

    def _on_exception(exc: Exception) -> None:
        report(on_error, check_exception(resolved_spec(), func_name, exc))

    def _after(context: BeforeContext, result: Any) -> Any:
        arguments, old = context

        report(on_error, check_return_value(resolved_spec(), func_name, result))
        report(on_error, check_type_vars(typed_signature(), func_name, arguments, result))
        consume(
            side_effect(
                partial(report, on_error), check_constraints(resolved_spec(), func_name, arguments, result, old)
            )
        )
        match item_predicate(typed_signature()):
            case Predicate() as item_p if isgeneratorfunction(func):
                return checked_items(result, item_p, func_name, on_error)
            case Predicate() as item_p if isasyncgenfunction(func):
                return checked_async_items(result, item_p, func_name, on_error)
            case _:
                return result

    wrapped = make_wrapper(func, _before, _on_exception, _after)
    wrapped.__dict__["__spec__"] = spec
    replace_in_module(func, wrapped)
    return wrapped
