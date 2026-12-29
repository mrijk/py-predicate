from collections.abc import AsyncIterator, Iterator
from functools import partial
from inspect import Parameter
from typing import Any, Protocol, TypeVar, get_origin

from predicate.always_true_predicate import always_true_p
from predicate.is_instance_predicate import is_instance_p
from predicate.predicate import Predicate
from predicate.result import Ok, Result
from predicate.spec.annotation import exercise_param_predicate
from predicate.spec.exercise.item import ExerciseItem
from predicate.spec.exercise.runner import async_run_exercise, run_exercise
from predicate.spec.hints import resolved_signature
from predicate.spec.spec import InvalidSpecError, Spec, SpecResult
from predicate.spec.spec_checking import resolve_spec, spec_from_signature


class CallableObject(Protocol):
    """An object with a __call__ method, whose signature is the one that gets exercised."""

    def __call__(self, *args: Any, **kwargs: Any) -> Any: ...


_VAR_KINDS = (Parameter.VAR_POSITIONAL, Parameter.VAR_KEYWORD)


def _instance_predicate(f: Predicate[Any], annotation: object) -> Predicate[Any]:
    try:
        return is_instance_p(f.klass)
    except NotImplementedError:
        origin = get_origin(annotation)
        return is_instance_p(origin) if origin is not None else always_true_p


def _param_predicate(f: CallableObject, parameter: Parameter) -> Predicate[Any]:
    match annotation := parameter.annotation:
        case _ if isinstance(f, Predicate) and parameter.kind not in _VAR_KINDS:
            return _instance_predicate(f, annotation)
        case TypeVar():
            return always_true_p
        case _:
            return exercise_param_predicate(parameter)


def _get_spec_from_class_annotation(f: CallableObject) -> SpecResult:
    return spec_from_signature(resolved_signature(f.__call__), type(f).__name__, partial(_param_predicate, f))


def _resolve_class_spec(f: CallableObject, spec: Spec | None) -> SpecResult:
    return resolve_spec(f, spec, partial(_get_spec_from_class_annotation, f))


def exercise_class(
    f: CallableObject, spec: Spec | None, n: int, seed: int
) -> Result[Iterator[ExerciseItem], InvalidSpecError]:
    return _resolve_class_spec(f, spec).and_then(lambda s: Ok(run_exercise(f, f.__call__, s, n, seed)))


def async_exercise_class(
    f: CallableObject, spec: Spec | None, n: int, seed: int
) -> Result[AsyncIterator[ExerciseItem], InvalidSpecError]:
    return _resolve_class_spec(f, spec).and_then(lambda s: Ok(async_run_exercise(f, f.__call__, s, n, seed)))
