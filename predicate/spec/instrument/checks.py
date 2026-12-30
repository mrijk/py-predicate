"""The checks an instrumented function's call goes through; each yields a Violation or None."""

from collections.abc import AsyncIterable, AsyncIterator, Callable, Iterator
from dataclasses import dataclass
from inspect import Signature
from typing import Any, Literal, get_args

from more_itertools import first_true, side_effect

from predicate.explain import explain
from predicate.predicate import Predicate
from predicate.result import Error, Ok, Result, unwrap
from predicate.spec.annotation import annotation_to_predicate
from predicate.spec.spec import Arguments, Spec, SpecViolationError, ret_name
from predicate.spec.type_vars import type_var_failure

type ViolationKind = Literal["parameter", "pre", "return", "type_var", "fn", "fn_p", "exception", "yield"]


class Violation(str):
    """A failed check: its message, with what failed kept apart so an on_error can filter or log by it.

    A str, so a handler that only wants the message (errors.append, print, `in`) keeps working. reason is what the
    predicate said, and None for a kind that has none; name is the parameter, for kind "parameter".
    """

    kind: ViolationKind
    function: str
    name: str | None
    reason: str | None

    def __new__(
        cls, message: str, kind: ViolationKind, function: str, name: str | None = None, reason: str | None = None
    ) -> "Violation":
        violation = super().__new__(cls, message)
        violation.kind, violation.function, violation.name, violation.reason = kind, function, name, reason
        return violation


OnError = Callable[[Violation], None]
type CheckResult = Result[None, Violation]


def report(on_error: OnError | None, result: CheckResult) -> None:
    """Hand an Error to on_error; without one, raise it as a SpecViolationError."""
    if on_error is None:
        unwrap(result.map_error(SpecViolationError))
    elif isinstance(result, Error):
        on_error(result.error)


def _failed(prefix: str, kind: ViolationKind, func_name: str, name: str | None = None) -> Callable[[str], Violation]:
    """Build the Violation for a predicate that failed with a reason."""
    return lambda reason: Violation(f"{prefix} Reason: {reason}", kind, func_name, name, reason)


def _get_reason(predicate: Predicate[Any], value: object) -> Result[None, str]:
    """Ok if the predicate holds, otherwise an Error holding the reason."""
    if predicate(value):
        return Ok(None)
    result = explain(predicate, value)
    return Error(result.get("reason") or str(result))


def _arg_reason(predicate: Predicate[Any], name: str, arguments: Arguments) -> Result[None, str]:
    return _get_reason(predicate, value=arguments[name]) if name in arguments else Ok(None)


def _check_parameter(p: Predicate[Any], name: str, func_name: str, arguments: Arguments) -> CheckResult:
    prefix = f"Parameter predicate for parameter '{name}' of function {func_name} failed."
    return _arg_reason(p, name, arguments).map_error(_failed(prefix, "parameter", func_name, name))


def _check_parameters(spec: Spec, func_name: str, arguments: Arguments) -> CheckResult:
    results = (_check_parameter(p, name, func_name, arguments) for name, p in spec["args"].items())
    return first_true(results, Ok(None), lambda r: isinstance(r, Error))


def _check_pre(spec: Spec, func_name: str, arguments: Arguments) -> CheckResult:
    if (pre := spec.get("pre")) and not pre(**arguments):
        args_str = ", ".join(f"{k}={v!r}" for k, v in arguments.items())
        return Error(
            Violation(f"pre condition for function {func_name} failed. Arguments: {args_str}", "pre", func_name)
        )
    return Ok(None)


def check_args(spec: Spec, func_name: str, arguments: Arguments) -> CheckResult:
    return _check_parameters(spec, func_name, arguments).and_then(lambda _: _check_pre(spec, func_name, arguments))


def check_return_value(spec: Spec, func_name: str, result: object) -> CheckResult:
    if not (return_p := spec.get("ret")):
        return Ok(None)
    return _get_reason(return_p, value=result).map_error(
        _failed(f"Return predicate for function {func_name} failed.", "return", func_name)
    )


def check_type_vars(sig: Signature, func_name: str, arguments: Arguments, result: object) -> CheckResult:
    return type_var_failure(sig, arguments, result).map_error(
        _failed(f"Type variable binding for function {func_name} failed.", "type_var", func_name)
    )


def _format_expected_exceptions(expected: type[BaseException] | tuple[type[BaseException], ...]) -> str:
    if isinstance(expected, tuple):
        return ", ".join(e.__name__ for e in expected)
    return expected.__name__


def check_exception(spec: Spec, func_name: str, exc: Exception) -> CheckResult:
    expected = spec.get("raises")
    if expected and not isinstance(exc, expected):
        message = (
            f"Unexpected exception {type(exc).__name__} for function {func_name}. "
            f"Expected: {_format_expected_exceptions(expected)}"
        )
        return Error(Violation(message, "exception", func_name))
    return Ok(None)


def _check_fn_constraints(
    spec: Spec, func_name: str, arguments: Arguments, result: object, old: Arguments
) -> CheckResult:
    if fn := spec.get("fn"):
        kwargs = {**arguments, ret_name(spec): result}

        if spec.get("snapshot"):
            kwargs["old"] = old

        if not fn(**kwargs):
            args_str = ", ".join(f"{k}={v!r}" for k, v in arguments.items())
            message = (
                f"fn constraint for function {func_name} failed. Arguments: {args_str}, {ret_name(spec)}={result!r}"
            )
            return Error(Violation(message, "fn", func_name))
    return Ok(None)


def _check_fn_p_constraints(
    spec: Spec, func_name: str, arguments: Arguments, result: object, old: Arguments
) -> CheckResult:
    if fn_p := spec.get("fn_p"):
        kwargs = dict(arguments)  # a copy: arguments belongs to the caller

        if spec.get("snapshot"):
            kwargs["old"] = old

        return _get_reason(fn_p(**kwargs), value=result).map_error(
            _failed(f"fn_p constraint for function {func_name} failed.", "fn_p", func_name)
        )
    return Ok(None)


def check_constraints(
    spec: Spec, func_name: str, arguments: Arguments, result: object, old: Arguments
) -> Iterator[CheckResult]:
    yield _check_fn_constraints(spec, func_name, arguments, result, old)
    yield _check_fn_p_constraints(spec, func_name, arguments, result, old)


def check_after(
    spec: Spec, sig: Signature, func_name: str, arguments: Arguments, result: object, old: Arguments
) -> Iterator[CheckResult]:
    # lazy: with a raising on_error the first failure stops the checks after it
    yield check_return_value(spec, func_name, result)
    yield check_type_vars(sig, func_name, arguments, result)
    yield from check_constraints(spec, func_name, arguments, result, old)


def item_predicate(sig: Signature) -> Predicate[Any] | None:
    # Iterator[T], Generator[T, ...], AsyncIterator[T], ...: T is always the first argument
    args = get_args(sig.return_annotation)
    return annotation_to_predicate(args[0]) if args else None


def _check_item(item_p: Predicate[Any], item: object, func_name: str) -> CheckResult:
    return _get_reason(item_p, item).map_error(
        _failed(f"Yield predicate for function {func_name} failed.", "yield", func_name)
    )


@dataclass(frozen=True, slots=True)
class Checked[T]:
    """A yielded-items stream paired with its checks: what the wrapper reports as the caller consumes it."""

    pairs: Iterator[tuple[T, CheckResult]]


@dataclass(frozen=True, slots=True)
class CheckedAsync[T]:
    """Like Checked, for an async generator."""

    pairs: AsyncIterator[tuple[T, CheckResult]]


def checked_items[T](items: Iterator[T], item_p: Predicate[Any], func_name: str) -> Iterator[tuple[T, CheckResult]]:
    return ((item, _check_item(item_p, item, func_name)) for item in items)


async def checked_async_items[T](
    items: AsyncIterable[T], item_p: Predicate[Any], func_name: str
) -> AsyncIterator[tuple[T, CheckResult]]:
    async for item in items:
        yield item, _check_item(item_p, item, func_name)


def reported[T](checked: Iterator[tuple[T, CheckResult]], on_error: OnError | None) -> Iterator[T]:
    """Report each item's check result as the item is consumed, then yield the item."""
    return (item for item, _ in side_effect(lambda pair: report(on_error, pair[1]), checked))


async def reported_async[T](
    checked: AsyncIterator[tuple[T, CheckResult]], on_error: OnError | None
) -> AsyncIterator[T]:
    async for item, result in checked:
        report(on_error, result)
        yield item
