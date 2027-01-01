"""Exercise a function whose types are declared with @overload and whose implementation has no annotations (#299)."""

import warnings
from collections.abc import AsyncIterator, Callable, Iterator
from itertools import chain
from types import MethodType
from typing import Any, get_overloads

from predicate.helpers import callable_name
from predicate.result import Error, Ok
from predicate.spec.exercise.item import ExerciseItem
from predicate.spec.exercise.runner import async_run_exercise, run_exercise
from predicate.spec.hints import resolved_signature
from predicate.spec.spec import Spec, SpecResult, UnresolvedAnnotationWarning

type Plan = tuple[Callable[..., Any], Spec]
"""An overload (it carries the signature) and the spec derived from it."""


def _describe(overload: Callable[..., Any]) -> str:
    return f"{callable_name(overload)}{resolved_signature(overload)}"


def _overloads(f: Callable[..., Any]) -> list[Callable[..., Any]]:
    # The overloads of a bound method have a self (or cls) of their own, bound to the same object as f
    overloads = list(get_overloads(f))
    return [MethodType(overload, f.__self__) for overload in overloads] if isinstance(f, MethodType) else overloads


def _usable(overload: Callable[..., Any], derive: Callable[[Callable[..., Any]], SpecResult]) -> Spec | None:
    match derive(overload):
        case Ok(spec):
            return spec
        case Error(error):
            warnings.warn(f"Skipped overload {_describe(overload)}: {error}", UnresolvedAnnotationWarning, stacklevel=2)
            return None


def overload_plans(f: Callable[..., Any], derive: Callable[[Callable[..., Any]], SpecResult]) -> list[Plan]:
    """Return the overloads of f a spec can be derived for, each with that spec."""
    derived = [(overload, _usable(overload, derive)) for overload in _overloads(f)]
    return [(overload, spec) for overload, spec in derived if spec is not None]


def exercise_overloads(f: Callable[..., Any], plans: list[Plan], n: int, seed: int) -> Iterator[ExerciseItem]:
    """Call f n times for the inputs of each overload and check the results against that overload's spec.

    Every overload is exercised with the same seed, so a failure replays from the one seed it reports.
    """
    return chain.from_iterable(
        run_exercise(f, overload, spec, n, seed, _describe(overload)) for overload, spec in plans
    )


async def async_exercise_overloads(
    f: Callable[..., Any], plans: list[Plan], n: int, seed: int
) -> AsyncIterator[ExerciseItem]:
    """Call f like exercise_overloads does, for an async f."""
    for overload, spec in plans:
        async for item in async_run_exercise(f, overload, spec, n, seed, _describe(overload)):
            yield item
