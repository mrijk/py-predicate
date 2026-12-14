"""The wrapper around an instrumented function, and the switch that turns instrumentation on and off."""

import os
import sys
from collections.abc import Callable, Iterator
from functools import partial, wraps
from typing import Any, NamedTuple

from more_itertools import consume, side_effect

from predicate.is_async_predicate import is_async_p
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


type _Before = Callable[..., tuple[Arguments, CheckResult]]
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


def _wrap_async(
    func: Callable[..., Any],
    before: _Before,
    snapshot: _Snapshot,
    on_exception: _OnException,
    after: _After,
    on_error: OnError | None,
) -> Callable[..., Any]:
    @wraps(func)
    async def wrapped(*args: object, **kwargs: object) -> Any:
        if not _enabled:
            return await func(*args, **kwargs)
        arguments, args_result = before(args, kwargs)
        report(on_error, args_result)
        context = snapshot(arguments)
        try:
            result = await func(*args, **kwargs)
        except Exception as exc:
            report(on_error, on_exception(exc))
            raise
        return _returned(after, context, result, on_error)

    return wrapped


def _wrap_sync(
    func: Callable[..., Any],
    before: _Before,
    snapshot: _Snapshot,
    on_exception: _OnException,
    after: _After,
    on_error: OnError | None,
) -> Callable[..., Any]:
    @wraps(func)
    def wrapped(*args: object, **kwargs: object) -> Any:
        if not _enabled:
            return func(*args, **kwargs)
        arguments, args_result = before(args, kwargs)
        report(on_error, args_result)
        context = snapshot(arguments)
        try:
            result = func(*args, **kwargs)
        except Exception as exc:
            report(on_error, on_exception(exc))
            raise
        return _returned(after, context, result, on_error)

    return wrapped


def make_wrapper(
    func: Callable[..., Any],
    before: _Before,
    snapshot: _Snapshot,
    on_exception: _OnException,
    after: _After,
    on_error: OnError | None,
) -> Callable[..., Any]:
    wrap = _wrap_async if is_async_p(func) else _wrap_sync
    return wrap(func, before, snapshot, on_exception, after, on_error)
