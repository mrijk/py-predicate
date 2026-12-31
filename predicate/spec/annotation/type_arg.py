"""The predicate for the classes type[X] stands for."""

import types
from collections.abc import Iterator
from typing import (
    Annotated,
    Any,
    Final,
    ForwardRef,
    Literal,
    TypeVar,
    Union,
    get_args,
    get_origin,
)

from predicate.function_predicate import fn_p
from predicate.generator.helpers import random_named_tuple_classes, random_typed_dict_classes
from predicate.is_named_tuple_predicate import is_named_tuple_class
from predicate.is_subclass_predicate import is_subclass_p
from predicate.predicate import Predicate
from predicate.spec.annotation.constants import union_origins
from predicate.spec.hints import resolve_or_any


def resolve(arg: Any, module_name: str, owner: str) -> Any:
    """Resolve strings and ForwardRefs, including ones nested in a generic alias (Any if unresolvable)."""
    if isinstance(arg, str | ForwardRef):
        return resolve_or_any(arg, module_name, owner)
    origin = get_origin(arg)
    if origin is None or origin in (Annotated, Literal):
        return arg
    raw_args = get_args(arg)
    args = tuple(resolve(value, module_name, owner) for value in raw_args)
    if args == raw_args:
        return arg
    if origin in union_origins:
        return Union[args]  # noqa: UP007  Union of a tuple; a single member stays itself
    return origin[args]


def bound_owner(type_var: TypeVar) -> str:
    return f"the bound of TypeVar {type_var.__name__}"


def _type_arg_class(arg: Any, module_name: str, owner: str) -> Any:
    arg = resolve(arg, module_name, owner)
    if arg is None:
        return types.NoneType
    if arg is Any:
        return object
    return get_origin(arg) or arg  # Function[Any] -> Function


def _type_arg_classes(arg: Any) -> tuple[Any, ...]:
    """Return the classes type[arg] stands for: a TypeVar's constraints or bound (else object), or arg itself."""
    if isinstance(arg, TypeVar):
        classes = arg.__constraints__ or (arg.__bound__ or object,)
        owner = bound_owner(arg)
        return tuple(_type_arg_class(klass, arg.__module__, owner) for klass in _flatten_unions(classes))
    return tuple(_type_arg_class(klass, "", "a type[...] annotation") for klass in _flatten_unions((arg,)))


# typing.NamedTuple and typing.TypedDict are functions at runtime: issubclass() and __subclasses__() reject them
_named_tuple_class_p: Final[Predicate[Any]] = fn_p(is_named_tuple_class, generate_true_fn=random_named_tuple_classes)


def is_typed_dict_class(klass: object) -> bool:
    # typing.is_typeddict doesn't recognize typing_extensions.TypedDict classes before Python 3.14
    return isinstance(klass, type) and issubclass(klass, dict) and hasattr(klass, "__required_keys__")


_typed_dict_class_p: Final[Predicate[Any]] = fn_p(is_typed_dict_class, generate_true_fn=random_typed_dict_classes)


def _is_typing_special(klass: object, name: str) -> bool:
    # typing.TypedDict and typing_extensions.TypedDict are different objects
    return getattr(klass, "__name__", None) == name and getattr(klass, "__module__", None) in (
        "typing",
        "typing_extensions",
    )


def type_arg_predicate(arg: Any) -> Predicate[Any]:
    """Return the predicate for the classes type[arg] stands for (without checking that the value is a class)."""
    match _type_arg_classes(arg):
        case (klass,) if _is_typing_special(klass, "NamedTuple"):
            return _named_tuple_class_p
        case (klass,) if _is_typing_special(klass, "TypedDict"):
            return _typed_dict_class_p
        case classes:
            return is_subclass_p(classes)


def _flatten_unions(classes: tuple[Any, ...]) -> Iterator[Any]:
    # A union inside type[...] stands for each of its members
    for klass in classes:
        if get_origin(klass) in union_origins:
            yield from _flatten_unions(get_args(klass))
        else:
            yield klass
