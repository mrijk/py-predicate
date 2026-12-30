import inspect
from collections.abc import AsyncIterator, Callable, Iterator
from functools import partial
from types import FunctionType, MethodType
from typing import Any

from predicate.is_async_predicate import is_async_p
from predicate.result import unwrap
from predicate.spec.exercise.class_ import CallableObject, async_exercise_class, exercise_class
from predicate.spec.exercise.function import async_exercise_function, exercise_function
from predicate.spec.exercise.item import ExerciseItem
from predicate.spec.exercise.seed import new_seed, seeded
from predicate.spec.spec import Spec


def exercise(
    f: Callable[..., Any], spec: Spec | None = None, n: int = 10, seed: int | None = None
) -> Iterator[ExerciseItem] | AsyncIterator[ExerciseItem]:
    """Call f with n generated inputs and check the results; the same seed gives the same inputs.

    Without a seed one is chosen, and a violation reports it: pass it back to replay the failure.
    """
    seed = new_seed() if seed is None else seed
    # A partial carries the signature of the function it wraps, so it's exercised like one (#362); a bound method or
    # classmethod has its self/cls bound already, so it is too (#511)
    is_func = isinstance(f, FunctionType | MethodType | partial)
    callable_object: CallableObject = f
    target = f if is_func else callable_object.__call__
    # An async generator function takes the async path too: its items are taken with async for (#380)
    is_async = is_async_p(target) or inspect.isasyncgenfunction(target)
    # the spec is resolved here, which can already draw random values (a TypeVar shared by parameters)
    with seeded(seed):
        if is_async:
            return unwrap(
                async_exercise_function(f, spec, n, seed) if is_func else async_exercise_class(f, spec, n, seed)
            )
        return unwrap(exercise_function(f, spec, n, seed) if is_func else exercise_class(f, spec, n, seed))
