from collections.abc import AsyncIterator, Callable, Iterator, Mapping
from inspect import Parameter
from typing import Any

from predicate.helpers import callable_name
from predicate.predicate import Predicate
from predicate.result import Error, Ok, Result, collect
from predicate.spec.exercise_helpers import (
    async_run_exercise,
    bind_shared_type_vars,
    check_signature_against_spec,
    exercise_param_predicate,
    get_return_predicate,
    is_skipped_param,
    no_spec_error,
    resolved_signature,
    run_exercise,
)
from predicate.spec.spec import ExerciseItem, InvalidSpecError, Spec, SpecResult


def _annotatable_parameters(parameters: Mapping[str, Parameter]) -> Iterator[tuple[str, Parameter]]:
    yield from ((key, parameter) for key, parameter in parameters.items() if not is_skipped_param(parameter))


def _param_predicate(f: Callable[..., Any], key: str, parameter: Parameter) -> Result[Predicate[Any], InvalidSpecError]:
    if parameter.annotation == parameter.empty:
        return Error(no_spec_error(callable_name(f), f"parameter '{key}' has no annotation"))
    return Ok(exercise_param_predicate(parameter))


def get_spec_from_function_annotation(f: Callable[..., Any]) -> SpecResult:
    sig = resolved_signature(f)

    if sig.return_annotation == sig.empty:
        return Error(no_spec_error(callable_name(f), "missing return annotation"))

    parameters = bind_shared_type_vars(dict(_annotatable_parameters(sig.parameters)))
    match collect({key: _param_predicate(f, key, parameter) for key, parameter in parameters.items()}):
        case Ok(args):
            return Ok({"args": args, "ret": get_return_predicate(sig)})
        case error:
            return error


def _resolve_function_spec(f: Callable[..., Any], spec: Spec | None) -> SpecResult:
    if not spec:
        return get_spec_from_function_annotation(f)
    return check_signature_against_spec(f, spec)


def exercise_function(
    f: Callable[..., Any], spec: Spec | None, n: int
) -> Result[Iterator[ExerciseItem], InvalidSpecError]:
    return _resolve_function_spec(f, spec).and_then(lambda s: Ok(run_exercise(f, f, s, n)))


def async_exercise_function(
    f: Callable[..., Any], spec: Spec | None, n: int
) -> Result[AsyncIterator[ExerciseItem], InvalidSpecError]:
    return _resolve_function_spec(f, spec).and_then(lambda s: Ok(async_run_exercise(f, f, s, n)))
