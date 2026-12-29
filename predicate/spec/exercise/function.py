from collections.abc import AsyncIterator, Callable, Iterator
from functools import partial
from typing import Any

from predicate.helpers import callable_name
from predicate.result import Ok, Result
from predicate.spec.annotation import exercise_param_predicate
from predicate.spec.exercise.item import ExerciseItem
from predicate.spec.exercise.runner import async_run_exercise, run_exercise
from predicate.spec.hints import resolved_signature
from predicate.spec.spec import InvalidSpecError, Spec, SpecResult
from predicate.spec.spec_checking import resolve_spec, spec_from_signature


def get_spec_from_function_annotation(f: Callable[..., Any]) -> SpecResult:
    return spec_from_signature(resolved_signature(f), callable_name(f), exercise_param_predicate)


def _resolve_function_spec(f: Callable[..., Any], spec: Spec | None) -> SpecResult:
    return resolve_spec(f, spec, partial(get_spec_from_function_annotation, f))


def exercise_function(
    f: Callable[..., Any], spec: Spec | None, n: int, seed: int
) -> Result[Iterator[ExerciseItem], InvalidSpecError]:
    return _resolve_function_spec(f, spec).and_then(lambda s: Ok(run_exercise(f, f, s, n, seed)))


def async_exercise_function(
    f: Callable[..., Any], spec: Spec | None, n: int, seed: int
) -> Result[AsyncIterator[ExerciseItem], InvalidSpecError]:
    return _resolve_function_spec(f, spec).and_then(lambda s: Ok(async_run_exercise(f, f, s, n, seed)))
