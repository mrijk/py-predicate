from collections.abc import Mapping
from inspect import Parameter
from typing import Any, AsyncIterator, Callable, Iterator

from predicate.spec.exercise_helpers import (
    async_run_exercise,
    bind_shared_type_vars,
    callable_name,
    check_signature_against_spec,
    exercise_param_predicate,
    get_return_predicate,
    is_skipped_param,
    no_spec_error,
    resolved_signature,
    run_exercise,
)
from predicate.spec.spec import Spec


def _annotatable_parameters(parameters: Mapping[str, Parameter]) -> Iterator[tuple[str, Parameter]]:
    yield from ((key, parameter) for key, parameter in parameters.items() if not is_skipped_param(parameter))


def get_spec_from_function_annotation(f: Callable[..., Any]) -> Spec:
    sig = resolved_signature(f)

    if sig.return_annotation == sig.empty:
        raise no_spec_error(callable_name(f), "missing return annotation")

    spec: Spec = {"args": {}, "ret": get_return_predicate(sig)}

    for key, parameter in bind_shared_type_vars(dict(_annotatable_parameters(sig.parameters))).items():
        if parameter.annotation == parameter.empty:
            raise no_spec_error(callable_name(f), f"parameter '{key}' has no annotation")
        spec["args"][key] = exercise_param_predicate(parameter)

    return spec


def _resolve_function_spec(f: Callable[..., Any], spec: Spec | None) -> Spec:
    if not spec:
        return get_spec_from_function_annotation(f)
    return check_signature_against_spec(f, spec)


def exercise_function(f: Callable[..., Any], spec: Spec | None, n: int) -> Iterator[tuple[Any, ...]]:
    return run_exercise(f, f, _resolve_function_spec(f, spec), n)


def async_exercise_function(f: Callable[..., Any], spec: Spec | None, n: int) -> AsyncIterator[tuple[Any, ...]]:
    return async_run_exercise(f, f, _resolve_function_spec(f, spec), n)
