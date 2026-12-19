"""Bind the type variables of a signature and check results against the bindings."""

import random
from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from inspect import Parameter, Signature
from itertools import chain
from operator import itemgetter
from typing import Any, Final, TypeVar, get_args, get_origin

from more_itertools import map_reduce

from predicate.result import Error, Ok, Result
from predicate.spec.annotation import annotation_to_predicate, union_origins

# ponytail: three candidate types; add more (e.g. bool, bytes) if the generators can build values and predicates for them
SHARED_TYPE_VAR_CHOICES: Final = (int, str, float)


def _parameters_of(annotation: object) -> tuple[Any, ...]:
    """Return the type parameters a generic alias is still open in, e.g. (T,) for list[T]; () for anything else."""
    return getattr(annotation, "__parameters__", ())


def type_vars_of(annotation: object) -> Iterator[TypeVar]:
    if isinstance(annotation, TypeVar):
        yield annotation
    yield from (p for p in _parameters_of(annotation) if isinstance(p, TypeVar))


def is_free_type_var(type_var: TypeVar) -> bool:
    return not type_var.__constraints__ and type_var.__bound__ is None


def substitute_type_vars(annotation: Any, bindings: Mapping[TypeVar, type]) -> object:
    if isinstance(annotation, TypeVar):
        return bindings.get(annotation, annotation)
    if parameters := _parameters_of(annotation):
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
    if not shared:
        return parameters
    bindings = {tv: random.choice(SHARED_TYPE_VAR_CHOICES) for tv in shared}  # noqa: S311
    return {key: p.replace(annotation=substitute_type_vars(p.annotation, bindings)) for key, p in parameters.items()}


# ponytail: not type_vars_of on purpose. That one also finds the T in Callable[[T], int], inside the parameter list;
# this one doesn't look there, since a Callable has no items to bind T from. Such an annotation is then checked as a
# whole by annotation_to_predicate (is it callable?), where counting it as having a T would let any value through.
def _has_type_var(annotation: object) -> bool:
    return isinstance(annotation, TypeVar) or any(_has_type_var(arg) for arg in get_args(annotation))


def _item_pairs(annotation: object, value: object) -> Iterator[tuple[object, object]]:
    """Yield (annotation, item) for each item of a container value: list[T] and [1, 2] give (T, 1) and (T, 2).

    Covers list, set, frozenset, dict (keys and values) and tuple; any other annotation has no items.
    """
    origin = get_origin(annotation)
    args = get_args(annotation)
    if origin in (list, set, frozenset) and isinstance(value, origin) and args:
        yield from ((args[0], item) for item in value)
    elif origin is dict and isinstance(value, dict) and len(args) == 2:
        key_type, value_type = args
        yield from chain.from_iterable(((key_type, key), (value_type, val)) for key, val in value.items())
    elif origin is tuple and isinstance(value, tuple) and args:
        item_types = [args[0]] * len(value) if args[-1] is Ellipsis else args
        yield from zip(item_types, value, strict=False)


def _bound_types(annotation: object, value: object) -> Iterator[tuple[TypeVar, type]]:
    """Yield (T, type) for each place a type variable occurs in an argument: T, list[T], dict[K, V], tuple[T, ...]."""
    if isinstance(annotation, TypeVar):
        yield annotation, type(value)
    else:
        yield from (
            bound
            for item_annotation, item in _item_pairs(annotation, value)
            for bound in _bound_types(item_annotation, item)
        )


def _conforms(annotation: Any, value: Any, bindings: Mapping[TypeVar, tuple[type, ...]]) -> bool:
    """Check value against a return annotation, where a bound type variable means an instance of its bound types."""
    if isinstance(annotation, TypeVar):
        return annotation not in bindings or isinstance(value, bindings[annotation])
    if not _has_type_var(annotation):
        return annotation_to_predicate(annotation)(value)
    if get_origin(annotation) in union_origins:
        return any(_conforms(arg, value, bindings) for arg in get_args(annotation))
    # ponytail: other generics (Callable[[T], U], Iterator[T], ...) have no items here: they can't be bound at runtime
    return all(_conforms(item_annotation, item, bindings) for item_annotation, item in _item_pairs(annotation, value))


def _argument_values(argument: Any, param: Parameter) -> Sequence[Any]:
    return argument if param.kind == Parameter.VAR_POSITIONAL else (argument,)


def _bindings_from_arguments(sig: Signature, arguments: Mapping[str, Any]) -> Mapping[TypeVar, tuple[type, ...]]:
    """Return the classes each type variable is bound to by the arguments, each class once."""
    param_values = (
        (param, value)
        for name, param in sig.parameters.items()
        if name in arguments
        for value in _argument_values(arguments[name], param)
    )
    bound = (pair for param, value in param_values for pair in _bound_types(param.annotation, value))
    return map_reduce(
        bound, keyfunc=itemgetter(0), valuefunc=itemgetter(1), reducefunc=lambda classes: tuple(set(classes))
    )


def type_var_failure(sig: Signature, arguments: Mapping[str, Any], result: Any) -> Result[None, str]:
    """Return an Error with why result isn't an instance of the types the arguments bind the return's type variables to (#258).

    No evidence (an empty container, T only in the return) means no check. Arguments needn't share one type.
    """
    if sig.return_annotation is sig.empty or not _has_type_var(sig.return_annotation):
        return Ok(None)

    bindings = _bindings_from_arguments(sig, arguments)
    if _conforms(sig.return_annotation, result, bindings):
        return Ok(None)
    # sorted: the classes come from a set, and a class hashes by address, so their order changes between runs
    names = ", ".join(f"{tv.__name__}={'|'.join(sorted(c.__name__ for c in cs))}" for tv, cs in bindings.items())
    return Error(f"{result!r} doesn't match the type variables bound by the arguments ({names})")
