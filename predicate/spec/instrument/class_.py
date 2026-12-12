from fnmatch import fnmatch
from functools import partial
from inspect import isfunction
from typing import Any

from more_itertools import consume, side_effect

from predicate.spec.instrument.checks import OnError, default_on_error
from predicate.spec.instrument.function import instrument_function, is_instrumented
from predicate.spec.spec import EMPTY_SPEC


def _get_descriptor(member: object) -> type | None:
    return type(member) if isinstance(member, (staticmethod, classmethod)) else None


def _function_of(member: Any) -> Any:
    return member.__func__ if _get_descriptor(member) else member


def _is_candidate(name: str, member: object, pattern: str | None) -> bool:
    func = _function_of(member)
    return isfunction(func) and not is_instrumented(func) and (pattern is None or fnmatch(name, pattern))


def _instrument_member(cls: type, name: str, on_error: OnError) -> None:
    member = vars(cls)[name]
    descriptor = _get_descriptor(member)
    wrapped = instrument_function(_function_of(member), EMPTY_SPEC, on_error)
    setattr(cls, name, descriptor(wrapped) if descriptor else wrapped)


def instrument_class(cls: type, pattern: str | None = None, on_error: OnError = default_on_error) -> None:
    # The names are collected first: setattr changes the class while we go through it
    names = [name for name, member in vars(cls).items() if _is_candidate(name, member, pattern)]
    consume(side_effect(partial(_instrument_member, cls, on_error=on_error), names))
