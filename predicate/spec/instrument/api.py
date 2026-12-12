from collections.abc import Callable
from fnmatch import fnmatch
from functools import partial
from inspect import getmembers, isclass, isfunction
from types import FunctionType, ModuleType
from typing import Any, Protocol, overload

from more_itertools import consume, side_effect

from predicate.spec.instrument.checks import OnError, default_on_error
from predicate.spec.instrument.class_ import instrument_class
from predicate.spec.instrument.function import instrument_function
from predicate.spec.spec import EMPTY_SPEC, Spec


def _instrument[**P, R](target: Callable[P, R], spec: Spec, on_error: OnError) -> Callable[P, R]:
    original = target  # isclass narrows target to type[object]; a class is handed back as the Callable it was
    if isclass(target):
        instrument_class(target, on_error=on_error)
        return original
    return instrument_function(target, spec, on_error)


class _Decorator(Protocol):
    """What instrument(spec) returns: a class stays the same class, a function keeps its parameters and result."""

    @overload
    def __call__[C: type](self, target: C, /) -> C: ...

    @overload
    def __call__[**P, R](self, target: Callable[P, R], /) -> Callable[P, R]: ...


@overload
def instrument[C: type](spec_or_func: C, *, on_error: OnError = ...) -> C: ...


@overload
def instrument[**P, R](spec_or_func: Callable[P, R], *, on_error: OnError = ...) -> Callable[P, R]: ...


@overload
def instrument(spec_or_func: Spec | None = None, *, on_error: OnError = ...) -> _Decorator: ...


def instrument(
    spec_or_func: Spec | Callable[..., Any] | None = None,
    *,
    on_error: OnError = default_on_error,
) -> Callable[..., Any]:
    if callable(spec_or_func):  # a bare @instrument on a function or class
        return _instrument(spec_or_func, EMPTY_SPEC, on_error)
    return partial(_instrument, spec=spec_or_func or EMPTY_SPEC, on_error=on_error)


def _include_in_module(func: FunctionType, module: ModuleType, pattern: str | None) -> bool:
    return func.__module__ == module.__name__ and (pattern is None or fnmatch(func.__name__, pattern))


def instrument_module(module: ModuleType, pattern: str | None = None, on_error: OnError = default_on_error) -> None:
    funcs = (func for _, func in getmembers(module, isfunction) if _include_in_module(func, module, pattern))
    consume(side_effect(partial(instrument_function, spec=EMPTY_SPEC, on_error=on_error), funcs))
