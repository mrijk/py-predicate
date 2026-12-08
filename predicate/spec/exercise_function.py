from collections.abc import AsyncIterator, Callable, Iterator
from functools import partial
from typing import Any

from predicate.helpers import callable_name
from predicate.result import Ok, Result
from predicate.spec.exercise_helpers import (
    async_run_exercise,
    exercise_param_predicate,
    resolve_spec,
    resolved_signature,
    run_exercise,
    spec_from_signature,
)
from predicate.spec.spec import ExerciseItem, InvalidSpecError, Spec, SpecResult


def get_spec_from_function_annotation(f: Callable[..., Any]) -> SpecResult:
    return spec_from_signature(resolved_signature(f), callable_name(f), exercise_param_predicate)


def exercise_function(
    f: Callable[..., Any], spec: Spec | None, n: int
) -> Result[Iterator[ExerciseItem], InvalidSpecError]:
    derive = partial(get_spec_from_function_annotation, f)
    return resolve_spec(f, spec, derive).and_then(lambda s: Ok(run_exercise(f, f, s, n)))


def async_exercise_function(
    f: Callable[..., Any], spec: Spec | None, n: int
) -> Result[AsyncIterator[ExerciseItem], InvalidSpecError]:
    derive = partial(get_spec_from_function_annotation, f)
    return resolve_spec(f, spec, derive).and_then(lambda s: Ok(async_run_exercise(f, f, s, n)))
