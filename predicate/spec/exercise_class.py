from collections.abc import AsyncIterator, Iterator
from inspect import Parameter
from typing import Any, Protocol, TypeVar, get_origin

from predicate import always_true_p, is_instance_p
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


class CallableObject(Protocol):
    """An object with a __call__ method, whose signature is the one that gets exercised."""

    def __call__(self, *args: Any, **kwargs: Any) -> Any: ...


def _get_spec_from_class_annotation(f: CallableObject) -> SpecResult:
    sig = resolved_signature(f.__call__)

    if sig.return_annotation == sig.empty:
        return Error(no_spec_error(type(f).__name__, "missing return annotation"))

    parameters = bind_shared_type_vars(
        {key: parameter for key, parameter in sig.parameters.items() if not is_skipped_param(parameter)}
    )
    args = collect({key: _param_predicate(f, key, parameter) for key, parameter in parameters.items()})
    return args.and_then(lambda a: Ok({"args": a, "ret": get_return_predicate(sig)}))


_VAR_KINDS = (Parameter.VAR_POSITIONAL, Parameter.VAR_KEYWORD)


def _instance_predicate(f: Predicate[Any], annotation: Any) -> Predicate[Any]:
    try:
        return is_instance_p(f.klass)
    except NotImplementedError:
        origin = get_origin(annotation)
        return is_instance_p(origin) if origin is not None else always_true_p


def _param_predicate(f: CallableObject, key: str, parameter: Parameter) -> Result[Predicate[Any], InvalidSpecError]:
    match annotation := parameter.annotation:
        case Parameter.empty:
            return Error(no_spec_error(type(f).__name__, f"parameter '{key}' has no annotation"))
        case _ if isinstance(f, Predicate) and parameter.kind not in _VAR_KINDS:
            return Ok(_instance_predicate(f, annotation))
        case TypeVar():
            return Ok(always_true_p)
        case _:
            return Ok(exercise_param_predicate(parameter))


def _resolve_class_spec(f: CallableObject, spec: Spec | None) -> SpecResult:
    if not spec:
        return _get_spec_from_class_annotation(f)
    return check_signature_against_spec(f, spec)


def exercise_class(f: CallableObject, spec: Spec | None, n: int) -> Result[Iterator[ExerciseItem], InvalidSpecError]:
    return _resolve_class_spec(f, spec).and_then(lambda s: Ok(run_exercise(f, f.__call__, s, n)))


def async_exercise_class(
    f: CallableObject, spec: Spec | None, n: int
) -> Result[AsyncIterator[ExerciseItem], InvalidSpecError]:
    return _resolve_class_spec(f, spec).and_then(lambda s: Ok(async_run_exercise(f, f.__call__, s, n)))
