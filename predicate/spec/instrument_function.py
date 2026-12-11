import os
import sys
from collections.abc import AsyncIterable, AsyncIterator, Callable, Container, Iterator, Mapping
from contextlib import suppress
from functools import cache, wraps
from inspect import Signature, isasyncgenfunction, isgeneratorfunction, signature, unwrap
from typing import Any, NamedTuple, cast, get_args

from more_itertools import first, first_true, only, side_effect

from predicate.explain import explain
from predicate.helpers import callable_name
from predicate.is_async_predicate import is_async_p
from predicate.predicate import Predicate
from predicate.result import Error, Ok, Result
from predicate.result import unwrap as unwrap_result
from predicate.spec.annotation_predicates import annotation_to_predicate, get_return_predicate, param_predicate
from predicate.spec.signatures import is_context_manager_function
from predicate.spec.signatures import resolved_signature as resolve_signature
from predicate.spec.spec import InvalidSpecError, Spec, SpecResult, SpecViolationError
from predicate.spec.spec_checking import check_ret_name, ret_name
from predicate.spec.type_vars import type_var_failure


class BeforeContext(NamedTuple):
    """What is known before a call: its bound arguments and the snapshots (spec's "snapshot") taken of them."""

    arguments: Mapping[str, Any]
    old: Mapping[str, Any]


def _enabled_from_environment(value: str | None) -> bool:
    return (value or "").strip().lower() not in {"0", "false", "no", "off"}


_enabled = _enabled_from_environment(os.environ.get("PREDICATE_INSTRUMENT"))


def set_instrumentation(enabled: bool) -> None:
    """Turn the checks of all instrumented functions on or off; when off they call the original function directly."""
    global _enabled
    _enabled = enabled


def is_instrumentation_enabled() -> bool:
    return _enabled


def _check_snapshot(sig: Signature, spec: Spec) -> Result[None, InvalidSpecError]:
    snapshot = spec.get("snapshot", {})
    if unknown := first(snapshot.keys() - sig.parameters.keys(), False):
        return Error(InvalidSpecError(f"Snapshot parameter '{unknown}' not in function signature"))
    if snapshot and "old" in sig.parameters:
        return Error(InvalidSpecError("Parameter 'old' is reserved when snapshots are configured"))
    return Ok(None)


def _annotated_predicates(sig: Signature, known: Container[str]) -> Iterator[tuple[str, Predicate[Any]]]:
    """Yield (name, predicate) for the annotated parameters that aren't in known."""
    for name, param in sig.parameters.items():
        if name not in known and param.annotation is not param.empty:
            with suppress(Exception):  # not critical: a parameter without a predicate is left unchecked
                yield name, param_predicate(param)


def _enriched(sig: Signature, spec: Spec) -> Spec:
    enriched: Spec = {**spec, "args": {**spec["args"], **dict(_annotated_predicates(sig, spec["args"]))}}

    if not enriched.get("ret") and sig.return_annotation is not sig.empty:
        enriched["ret"] = get_return_predicate(sig)

    return enriched


def enrich_spec(func: Callable[..., Any], spec: Spec) -> SpecResult:
    sig = resolve_signature(func)  # unresolvable annotations become Any, with an UnresolvedAnnotationWarning
    return (
        _check_snapshot(sig, spec)
        .and_then(lambda _: check_ret_name(sig, spec))
        .and_then(lambda _: Ok(_enriched(sig, spec)))
    )


OnError = Callable[[str], None]


def default_on_error(message: str) -> None:
    raise SpecViolationError(message)


def is_instrumented(func: Callable[..., Any]) -> bool:
    return hasattr(func, "__spec__")


def _get_reason(predicate: Predicate[Any], value: Any) -> str | None:
    if predicate(value):
        return None
    result = explain(predicate, value)
    return result.get("reason") or str(result)


def _check_args(spec: Spec, func_name: str, arguments: Mapping[str, Any]) -> str | None:
    failures = (
        (name, reason)
        for name, predicate in spec["args"].items()
        if name in arguments and (reason := _get_reason(predicate, value=arguments[name]))
    )
    if failure := first_true(failures):
        name, reason = failure
        return f"Parameter predicate for parameter '{name}' of function {func_name} failed. Reason: {reason}"

    if (pre := spec.get("pre")) and not pre(**arguments):
        args_str = ", ".join(f"{k}={v!r}" for k, v in arguments.items())
        return f"pre condition for function {func_name} failed. Arguments: {args_str}"
    return None


def _check_return_value(spec: Spec, func_name: str, result: object) -> str | None:
    if (return_p := spec.get("ret")) and (reason := _get_reason(return_p, value=result)):
        return f"Return predicate for function {func_name} failed. Reason: {reason}"
    return None


def _check_type_vars(sig: Signature, func_name: str, arguments: Mapping[str, Any], result: Any) -> str | None:
    if reason := type_var_failure(sig, arguments, result):
        return f"Type variable binding for function {func_name} failed. Reason: {reason}"
    return None


def _format_expected_exceptions(expected: type[BaseException] | tuple[type[BaseException], ...]) -> str:
    if isinstance(expected, tuple):
        return ", ".join(e.__name__ for e in expected)
    return expected.__name__


def _check_exception(spec: Spec, func_name: str, exc: Exception) -> str | None:
    expected = spec.get("raises")
    if expected and not isinstance(exc, expected):
        return (
            f"Unexpected exception {type(exc).__name__} for function {func_name}. "
            f"Expected: {_format_expected_exceptions(expected)}"
        )
    return None


def _check_fn_constraints(
    spec: Spec, func_name: str, arguments: Mapping[str, Any], result: Any, old: Mapping[str, Any]
) -> Iterator[str]:
    if fn := spec.get("fn"):
        kwargs = {**arguments, ret_name(spec): result}

        if spec.get("snapshot"):
            kwargs["old"] = old

        if not fn(**kwargs):
            args_str = ", ".join(f"{k}={v!r}" for k, v in arguments.items())
            yield f"fn constraint for function {func_name} failed. Arguments: {args_str}, {ret_name(spec)}={result!r}"


def _check_fn_p_constraints(
    spec: Spec, func_name: str, arguments: Mapping[str, Any], result: Any, old: Mapping[str, Any]
) -> Iterator[str]:
    if fn_p := spec.get("fn_p"):
        kwargs = dict(arguments)  # a copy: arguments belongs to the caller

        if spec.get("snapshot"):
            kwargs["old"] = old

        p = fn_p(**kwargs)
        if reason := _get_reason(p, value=result):
            yield f"fn_p constraint for function {func_name} failed. Reason: {reason}"


def _check_constraints(
    spec: Spec, func_name: str, arguments: Mapping[str, Any], result: Any, old: Mapping[str, Any]
) -> Iterator[str]:
    yield from _check_fn_constraints(spec, func_name, arguments, result, old)
    yield from _check_fn_p_constraints(spec, func_name, arguments, result, old)


def _item_predicate(sig: Signature) -> Predicate[Any] | None:
    # Iterator[T], Generator[T, ...], AsyncIterator[T], ...: T is always the first argument
    args = get_args(sig.return_annotation)
    return annotation_to_predicate(args[0]) if args else None


def _check_item(item_p: Predicate[Any], item: Any, func_name: str, on_error: OnError) -> None:
    if reason := _get_reason(item_p, item):
        on_error(f"Yield predicate for function {func_name} failed. Reason: {reason}")


def _checked_items[T](items: Iterator[T], item_p: Predicate[Any], func_name: str, on_error: OnError) -> Iterator[T]:
    return side_effect(lambda item: _check_item(item_p, item, func_name, on_error), items)


async def _checked_async_items[T](
    items: AsyncIterable[T], item_p: Predicate[Any], func_name: str, on_error: OnError
) -> AsyncIterator[T]:
    async for item in items:
        _check_item(item_p, item, func_name, on_error)
        yield item


def _replace_in_module(func: Callable[..., Any], wrapped: Callable[..., Any]) -> None:
    # A partial or a callable instance has no __name__: it isn't a module-level function to replace (#362)
    name = getattr(func, "__name__", None)
    module = sys.modules.get(getattr(func, "__module__", None) or "")
    if name and module and hasattr(module, name):
        setattr(module, name, wrapped)


def _report(on_error: OnError, error: str | None) -> None:
    if error:
        on_error(error)


type _Before = Callable[..., BeforeContext]
type _OnException = Callable[[Exception], None]
type _After = Callable[[BeforeContext, Any], Any]


def _wrap_async(
    func: Callable[..., Any], before: _Before, on_exception: _OnException, after: _After
) -> Callable[..., Any]:
    @wraps(func)
    async def wrapped(*args: Any, **kwargs: Any) -> Any:
        if not _enabled:
            return await func(*args, **kwargs)
        arguments = before(args, kwargs)
        try:
            result = await func(*args, **kwargs)
        except Exception as exc:
            on_exception(exc)
            raise
        return after(arguments, result)

    return wrapped


def _wrap_sync(
    func: Callable[..., Any], before: _Before, on_exception: _OnException, after: _After
) -> Callable[..., Any]:
    @wraps(func)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        if not _enabled:
            return func(*args, **kwargs)
        arguments = before(args, kwargs)
        try:
            result = func(*args, **kwargs)
        except Exception as exc:
            on_exception(exc)
            raise
        return after(arguments, result)

    return wrapped


def _make_wrapper(
    func: Callable[..., Any], before: _Before, on_exception: _OnException, after: _After
) -> Callable[..., Any]:
    wrap = _wrap_async if is_async_p(func) else _wrap_sync
    return wrap(func, before, on_exception, after)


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
    resolved_signature = cache(lambda: signature(func))
    resolved_spec = cache(lambda: unwrap_result(enrich_spec(func, spec)))
    typed_signature = cache(lambda: resolve_signature(func))

    def _before(args: tuple[Any, ...], kwargs: Mapping[str, Any]) -> BeforeContext:
        bound = resolved_signature().bind(*args, **kwargs)
        bound.apply_defaults()

        arguments = bound.arguments

        _report(on_error, _check_args(resolved_spec(), func_name, arguments))

        old = {name: capture(arguments[name]) for name, capture in resolved_spec().get("snapshot", {}).items()}

        return BeforeContext(arguments, old)

    def _on_exception(exc: Exception) -> None:
        _report(on_error, _check_exception(resolved_spec(), func_name, exc))

    def _after(context: BeforeContext, result: Any) -> Any:
        arguments, old = context

        _report(on_error, _check_return_value(resolved_spec(), func_name, result))
        _report(on_error, _check_type_vars(typed_signature(), func_name, arguments, result))
        _report(on_error, only(_check_constraints(resolved_spec(), func_name, arguments, result, old)))
        match _item_predicate(typed_signature()):
            case Predicate() as item_p if isgeneratorfunction(func):
                return _checked_items(result, item_p, func_name, on_error)
            case Predicate() as item_p if isasyncgenfunction(func):
                return _checked_async_items(result, item_p, func_name, on_error)
            case _:
                return result

    wrapped = _make_wrapper(func, _before, _on_exception, _after)
    wrapped.__spec__ = spec  # type: ignore
    _replace_in_module(func, wrapped)
    return wrapped
