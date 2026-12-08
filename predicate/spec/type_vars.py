"""Bind the type variables of a signature and check results against the bindings."""

import random
from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from inspect import Parameter, Signature
from operator import itemgetter
from typing import Any, Final, TypeVar, get_args, get_origin

from more_itertools import map_reduce

from predicate.spec.annotation_predicates import annotation_to_predicate, union_origins

# ponytail: three candidate types; add more (e.g. bool, bytes) if the generators can build values and predicates for them
SHARED_TYPE_VAR_CHOICES: Final = (int, str, float)


def type_vars_of(annotation: object) -> Iterator[TypeVar]:
    if isinstance(annotation, TypeVar):
        yield annotation
    yield from (p for p in getattr(annotation, "__parameters__", ()) if isinstance(p, TypeVar))


def is_free_type_var(type_var: TypeVar) -> bool:
    return not type_var.__constraints__ and type_var.__bound__ is None


def substitute_type_vars(annotation: Any, bindings: Mapping[TypeVar, type]) -> Any:
    if isinstance(annotation, TypeVar):
        return bindings.get(annotation, annotation)
    if parameters := getattr(annotation, "__parameters__", ()):
        try:
            return annotation[tuple(bindings.get(p, p) for p in parameters)]
        except TypeError:  # e.g. a ParamSpec in an unusual position: keep the annotation as it is
            return annotation
    return annotation


def bind_shared_type_vars(parameters: Mapping[str, Parameter]) -> Mapping[str, Parameter]:
    """Replace each free TypeVar that more than one parameter uses by one concrete type, chosen per call.

    Generating the parameters independently would pair e.g. a mixed list for Iterable[T] with a predicate for Predicate[T]
    that can't evaluate its items. A TypeVar used by one parameter is left alone, it is already one kind of value (#375).
    """
    users = Counter(tv for p in parameters.values() for tv in set(type_vars_of(p.annotation)) if is_free_type_var(tv))
    shared = [tv for tv, count in users.items() if count > 1]
    bindings = {tv: random.choice(SHARED_TYPE_VAR_CHOICES) for tv in shared}  # noqa: S311
    return {
        key: p.replace(annotation=substitute_type_vars(p.annotation, bindings)) if bindings else p
        for key, p in parameters.items()
    }


def _has_type_var(annotation: object) -> bool:
    return isinstance(annotation, TypeVar) or any(_has_type_var(arg) for arg in get_args(annotation))


def _bound_types(annotation: Any, value: Any) -> Iterator[tuple[TypeVar, type]]:
    """Yield (T, type) for each place a type variable occurs in an argument: T, list[T], dict[K, V], tuple[T, ...]."""
    origin = get_origin(annotation)
    args = get_args(annotation)
    if isinstance(annotation, TypeVar):
        yield annotation, type(value)
    elif origin in (list, set, frozenset) and isinstance(value, origin) and args:
        yield from (bound for item in value for bound in _bound_types(args[0], item))
    elif origin is dict and isinstance(value, dict) and len(args) == 2:
        yield from (bound for k, v in value.items() for bound in (*_bound_types(args[0], k), *_bound_types(args[1], v)))
    elif origin is tuple and isinstance(value, tuple) and args:
        item_types = [args[0]] * len(value) if args[-1] is Ellipsis else args
        yield from (bound for t, item in zip(item_types, value, strict=False) for bound in _bound_types(t, item))


def _conforms(annotation: Any, value: Any, bindings: Mapping[TypeVar, tuple[type, ...]]) -> bool:  # complexipy: ignore
    """Check value against a return annotation, where a bound type variable means an instance of its bound types."""
    origin = get_origin(annotation)
    args = get_args(annotation)
    if isinstance(annotation, TypeVar):
        return annotation not in bindings or isinstance(value, bindings[annotation])
    if not _has_type_var(annotation):
        return annotation_to_predicate(annotation)(value)
    if origin in union_origins:
        return any(_conforms(arg, value, bindings) for arg in args)
    if origin in (list, set, frozenset) and isinstance(value, origin):
        return all(_conforms(args[0], item, bindings) for item in value)
    if origin is dict and isinstance(value, dict) and len(args) == 2:
        return all(_conforms(args[0], k, bindings) and _conforms(args[1], v, bindings) for k, v in value.items())
    if origin is tuple and isinstance(value, tuple) and args:
        item_types = [args[0]] * len(value) if args[-1] is Ellipsis else args
        return all(_conforms(t, item, bindings) for t, item in zip(item_types, value, strict=False))
    return True  # ponytail: other generics (Callable[[T], U], Iterator[T], ...) can't be bound at runtime


def type_var_failure(sig: Signature, arguments: Mapping[str, Any], result: Any) -> str | None:
    """Return why result isn't an instance of the types the arguments bind the return's type variables to (#258).

    No evidence (an empty container, T only in the return) means no check. Arguments needn't share one type.
    """
    if sig.return_annotation is sig.empty or not _has_type_var(sig.return_annotation):
        return None

    bound = _get_bound_arguments(sig, arguments)

    bindings = {type_var: tuple(classes) for type_var, classes in bound.items()}
    if _conforms(sig.return_annotation, result, bindings):
        return None
    names = ", ".join(f"{tv.__name__}={'|'.join(c.__name__ for c in cs)}" for tv, cs in bindings.items())
    return f"{result!r} doesn't match the type variables bound by the arguments ({names})"


def _get_values(argument: Any, param: Parameter) -> Sequence[Any]:
    return argument if param.kind == Parameter.VAR_POSITIONAL else (argument,)


def _get_bound_arguments(sig: Signature, arguments: Mapping[str, Any]) -> Mapping[TypeVar, frozenset[type]]:
    param_values = (
        (param, value)
        for name, param in sig.parameters.items()
        if name in arguments
        for value in _get_values(arguments[name], param)
    )
    bound = (pair for param, value in param_values for pair in _bound_types(param.annotation, value))
    return map_reduce(bound, keyfunc=itemgetter(0), valuefunc=itemgetter(1), reducefunc=frozenset)
