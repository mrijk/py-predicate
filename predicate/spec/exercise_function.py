from collections.abc import AsyncIterator, Callable, Iterator
from functools import partial
from typing import Any

from predicate.helpers import callable_name
from predicate.result import Ok, Result
from predicate.spec.annotation_predicates import exercise_param_predicate
from predicate.spec.exercise_runner import async_run_exercise, run_exercise
from predicate.spec.signatures import resolved_signature
from predicate.spec.spec import ExerciseItem, InvalidSpecError, Spec, SpecResult
from predicate.spec.spec_checking import resolve_spec, spec_from_signature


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
