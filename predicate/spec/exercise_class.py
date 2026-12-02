from inspect import Parameter
from typing import Any, AsyncIterator, Callable, Iterator, TypeVar, get_origin

from predicate import always_true_p, is_instance_p
from predicate.predicate import Predicate
from predicate.result import unwrap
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
from predicate.spec.spec import Spec


def _get_spec_from_class_annotation(f: Callable[..., Any]) -> Spec:
    sig = resolved_signature(f.__call__)  # type: ignore
    name = type(f).__name__

    if sig.return_annotation == sig.empty:
        raise no_spec_error(name, "missing return annotation")

    spec: Spec = {"args": {}, "ret": get_return_predicate(sig)}

    parameters = {
        key: parameter for key, parameter in sig.parameters.items() if key != "self" and not is_skipped_param(parameter)
    }

    for key in parameters:
        parameter = parameters[key]
        spec["args"][key] = _get_param_predicate(f, key, parameter)

    return spec


def _get_param_predicate(f: Callable[..., Any], key: str, parameter: Parameter) -> Predicate[Any]:
    annotation = parameter.annotation
    name = type(f).__name__

    if annotation == parameter.empty:
        raise no_spec_error(name, f"parameter '{key}' has no annotation")

    if isinstance(f, Predicate) and parameter.kind not in (Parameter.VAR_POSITIONAL, Parameter.VAR_KEYWORD):
        try:
            return is_instance_p(f.klass)
        except NotImplementedError:
            origin = get_origin(annotation)
            return is_instance_p(origin) if origin is not None else always_true_p
    elif type(annotation) is TypeVar:
        return always_true_p
    else:
        return exercise_param_predicate(parameter)


def _resolve_class_spec(f: Callable[..., Any], spec: Spec | None) -> Spec:
    if not spec:
        return _get_spec_from_class_annotation(f)
    return unwrap(check_signature_against_spec(f, spec))


def exercise_class(f: Callable[..., Any], spec: Spec | None, n: int) -> Iterator[tuple[Any, ...]]:
    return run_exercise(f, f.__call__, _resolve_class_spec(f, spec), n)  # type: ignore[operator]


def async_exercise_class(f: Callable[..., Any], spec: Spec | None, n: int) -> AsyncIterator[tuple[Any, ...]]:
    return async_run_exercise(f, f.__call__, _resolve_class_spec(f, spec), n)  # type: ignore[operator]
