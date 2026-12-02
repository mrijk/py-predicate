from collections.abc import AsyncIterator, Callable, Iterator
from inspect import Parameter
from typing import Any, TypeVar, get_origin

from predicate import always_true_p, is_instance_p
from predicate.predicate import Predicate
from predicate.result import Error, Ok, Result, collect
from predicate.spec.exercise_helpers import (
    async_run_exercise,
    check_signature_against_spec,
    exercise_param_predicate,
    get_return_predicate,
    is_skipped_param,
    no_spec_error,
    resolved_signature,
    run_exercise,
)
from predicate.spec.spec import InvalidSpecError, Spec, SpecResult


def _get_spec_from_class_annotation(f: Callable[..., Any]) -> SpecResult:
    sig = resolved_signature(f.__call__)  # type: ignore

    if sig.return_annotation == sig.empty:
        return Error(no_spec_error(type(f).__name__, "missing return annotation"))

    parameters = {
        key: parameter for key, parameter in sig.parameters.items() if key != "self" and not is_skipped_param(parameter)
    }
    args = collect({key: _get_param_predicate(f, key, parameter) for key, parameter in parameters.items()})
    return args.and_then(lambda a: Ok({"args": a, "ret": get_return_predicate(sig)}))


def _get_param_predicate(
    f: Callable[..., Any], key: str, parameter: Parameter
) -> Result[Predicate[Any], InvalidSpecError]:
    annotation = parameter.annotation
    name = type(f).__name__

    if annotation == parameter.empty:
        return Error(no_spec_error(name, f"parameter '{key}' has no annotation"))

    if isinstance(f, Predicate) and parameter.kind not in (Parameter.VAR_POSITIONAL, Parameter.VAR_KEYWORD):
        try:
            return Ok(is_instance_p(f.klass))
        except NotImplementedError:
            origin = get_origin(annotation)
            return Ok(is_instance_p(origin) if origin is not None else always_true_p)
    elif type(annotation) is TypeVar:
        return Ok(always_true_p)
    else:
        return Ok(exercise_param_predicate(parameter))


def _resolve_class_spec(f: Callable[..., Any], spec: Spec | None) -> SpecResult:
    if not spec:
        return _get_spec_from_class_annotation(f)
    return check_signature_against_spec(f, spec)


def exercise_class(
    f: Callable[..., Any], spec: Spec | None, n: int
) -> Result[Iterator[tuple[Any, ...]], InvalidSpecError]:
    return _resolve_class_spec(f, spec).and_then(lambda s: Ok(run_exercise(f, f.__call__, s, n)))  # type: ignore[operator]


def async_exercise_class(
    f: Callable[..., Any], spec: Spec | None, n: int
) -> Result[AsyncIterator[tuple[Any, ...]], InvalidSpecError]:
    return _resolve_class_spec(f, spec).and_then(lambda s: Ok(async_run_exercise(f, f.__call__, s, n)))  # type: ignore[operator]
