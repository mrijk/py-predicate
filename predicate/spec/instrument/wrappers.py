"""The wrapper around an instrumented function, and the switch that turns instrumentation on and off."""

import os
import sys
from collections.abc import Callable
from functools import wraps
from typing import Any, NamedTuple

from predicate.is_async_predicate import is_async_p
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


type _Before = Callable[..., BeforeContext]
type _OnException = Callable[[Exception], None]
type _After = Callable[[BeforeContext, Any], Any]


def _wrap_async(
    func: Callable[..., Any], before: _Before, on_exception: _OnException, after: _After
) -> Callable[..., Any]:
    @wraps(func)
    async def wrapped(*args: object, **kwargs: object) -> Any:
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
    def wrapped(*args: object, **kwargs: object) -> Any:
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


def make_wrapper(
    func: Callable[..., Any], before: _Before, on_exception: _OnException, after: _After
) -> Callable[..., Any]:
    wrap = _wrap_async if is_async_p(func) else _wrap_sync
    return wrap(func, before, on_exception, after)
