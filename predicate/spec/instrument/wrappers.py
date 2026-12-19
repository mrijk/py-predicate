"""The wrapper around an instrumented function, and the switch that turns instrumentation on and off."""

import os
import sys
from collections.abc import Callable, Iterator, Mapping
from functools import partial, wraps
from typing import Any, NamedTuple

from more_itertools import consume, side_effect

from predicate.is_async_predicate import is_async_p
from predicate.result import Error, Ok, Result, unwrap
from predicate.spec.instrument.checks import (
    Checked,
    CheckedAsync,
    CheckResult,
    OnError,
    report,
    reported,
    reported_async,
)
from predicate.spec.spec import Arguments


class BeforeContext(NamedTuple):
    """What is known before a call: its bound arguments and the snapshots (spec's "snapshot") taken of them."""

    arguments: Arguments
    old: Arguments


def _enabled_from_environment(value: str | None) -> bool:
    return (value or "").strip().lower() not in {"0", "false", "no", "off"}


_enabled = _enabled_from_environment(os.environ.get("PREDICATE_INSTRUMENT"))


def set_instrumentation(enabled: bool) -> None:
    """Turn the checks of all instrumented functions on or off; when off they call the original function directly."""
    global _enabled
    _enabled = enabled


def is_instrumentation_enabled() -> bool:
    return _enabled


def replace_in_module(func: Callable[..., Any], wrapped: Callable[..., Any]) -> None:
    # A partial or a callable instance has no __name__: it isn't a module-level function to replace (#362)
    name = getattr(func, "__name__", None)
    module = sys.modules.get(getattr(func, "__module__", None) or "")
    if name and module and hasattr(module, name):
        setattr(module, name, wrapped)


type _Bind = Callable[..., Arguments]
type _Check = Callable[[Arguments], CheckResult]
type _Snapshot = Callable[[Arguments], BeforeContext]
type _OnException = Callable[[Exception], CheckResult]
type _After = Callable[[BeforeContext, Any], tuple[Any, Iterator[CheckResult]]]


def _returned(after: _After, context: BeforeContext, result: Any, on_error: OnError | None) -> Any:
    """Report the after-call checks one by one, stopping at the first failure if on_error raises."""
    value, checks = after(context, result)
    consume(side_effect(partial(report, on_error), checks))
    match value:
        case Checked(pairs):
            return reported(pairs, on_error)
        case CheckedAsync(pairs):
            return reported_async(pairs, on_error)
        case _:
            return value


def _before(
    bind: _Bind,
    check: _Check,
    snapshot: _Snapshot,
    on_error: OnError | None,
    args: tuple[object, ...],
    kwargs: Mapping[str, object],
) -> BeforeContext:
    """Bind, report the argument check, then snapshot: the check is reported before a snapshot function can fail."""

    def checked(arguments: Arguments) -> Arguments:
        report(on_error, check(arguments))
        return arguments

    return Ok(bind(args, kwargs)).map(checked).map(snapshot).value


def _call(func: Callable[..., Any], args: tuple[object, ...], kwargs: Mapping[str, object]) -> Result[Any, Exception]:
    try:
        return Ok(func(*args, **kwargs))
    except Exception as exc:
        return Error(exc)


async def _call_async(
    func: Callable[..., Any], args: tuple[object, ...], kwargs: Mapping[str, object]
) -> Result[Any, Exception]:
    try:
        return Ok(await func(*args, **kwargs))
    except Exception as exc:
        return Error(exc)


def _finished(
    outcome: Result[Any, Exception],
    after: _After,
    on_exception: _OnException,
    context: BeforeContext,
    on_error: OnError | None,
) -> Any:
    """Return the checked value of an Ok; report an Error, then raise the original exception."""
    match outcome:
        case Ok(value):
            return _returned(after, context, value, on_error)
        case Error(exc):
            report(on_error, on_exception(exc))
            return unwrap(outcome)


def _wrap_async(
    func: Callable[..., Any],
    bind: _Bind,
    check: _Check,
    snapshot: _Snapshot,
    on_exception: _OnException,
    after: _After,
    on_error: OnError | None,
) -> Callable[..., Any]:
    @wraps(func)
    async def wrapped(*args: object, **kwargs: object) -> Any:
        if not _enabled:
            return await func(*args, **kwargs)
        context = _before(bind, check, snapshot, on_error, args, kwargs)
        outcome = await _call_async(func, args, kwargs)
        return _finished(outcome, after, on_exception, context, on_error)

    return wrapped


def _wrap_sync(
    func: Callable[..., Any],
    bind: _Bind,
    check: _Check,
    snapshot: _Snapshot,
    on_exception: _OnException,
    after: _After,
    on_error: OnError | None,
) -> Callable[..., Any]:
    @wraps(func)
    def wrapped(*args: object, **kwargs: object) -> Any:
        if not _enabled:
            return func(*args, **kwargs)
        context = _before(bind, check, snapshot, on_error, args, kwargs)
        outcome = _call(func, args, kwargs)
        return _finished(outcome, after, on_exception, context, on_error)

    return wrapped


def make_wrapper(
    func: Callable[..., Any],
    bind: _Bind,
    check: _Check,
    snapshot: _Snapshot,
    on_exception: _OnException,
    after: _After,
    on_error: OnError | None,
) -> Callable[..., Any]:
    wrap = _wrap_async if is_async_p(func) else _wrap_sync
    return wrap(func, bind, check, snapshot, on_exception, after, on_error)
