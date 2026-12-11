"""Turn type annotations into predicates."""

import collections.abc
import io
import sys
import types
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from functools import reduce
from inspect import Parameter, Signature
from itertools import chain
from operator import and_
from typing import (
    IO,
    Annotated,
    Any,
    BinaryIO,
    Final,
    ForwardRef,
    Literal,
    LiteralString,
    Never,
    NewType,
    NoReturn,
    NotRequired,
    Required,
    TextIO,
    Tuple,
    TypeAliasType,
    TypeGuard,
    TypeVar,
    Union,
    Unpack,
    get_args,
    get_origin,
)

from more_itertools import first, first_true

from predicate.all_predicate import all_p
from predicate.always_false_predicate import always_false_p
from predicate.always_true_predicate import always_true_p
from predicate.dict_of_predicate import is_dict_of_p
from predicate.eq_predicate import eq_p
from predicate.frozendict_of_predicate import is_frozendict_of_p
from predicate.frozenset_of_predicate import is_frozenset_of_p
from predicate.function_predicate import fn_p
from predicate.generator.helpers import random_named_tuple_classes, random_typed_dict_classes
from predicate.has_length_predicate import is_empty_p
from predicate.in_predicate import in_p
from predicate.is_instance_predicate import is_dict_p, is_instance_p, is_str_p, is_tuple_p
from predicate.is_named_tuple_predicate import is_named_tuple_class
from predicate.is_none_predicate import is_none_p
from predicate.is_predicate_of_p import is_predicate_of_p
from predicate.is_subclass_predicate import is_subclass_p
from predicate.list_of_predicate import is_list_of_p
from predicate.or_predicate import or_p
from predicate.predicate import Predicate
from predicate.set_of_predicate import is_set_of_p
from predicate.spec.annotated_constraints import constraint_predicates
from predicate.spec.signatures import class_hints, resolve_or_any
from predicate.struct_predicate import is_struct_p
from predicate.tuple_of_predicate import is_tuple_of_p
from predicate.type_var_predicate import ConstrainedTypeVarPredicate, FreeTypeVarPredicate

_type_narrowing_origins: frozenset[object] = frozenset({TypeGuard})


if sys.version_info >= (3, 13):  # pragma: no cover
    from typing import TypeIs

    _type_narrowing_origins |= {TypeIs}


union_origins: frozenset[object] = frozenset({Union, types.UnionType})


# Abstract collections whose single type argument is the item type; typing.Sequence etc. have the same origins
_item_collection_origins: frozenset[object] = frozenset(
    {
        collections.abc.Collection,
        collections.abc.MutableSequence,
        collections.abc.MutableSet,
        collections.abc.Reversible,
        collections.abc.Sequence,
        collections.abc.Set,
    }
)


_mapping_origins: frozenset[object] = frozenset({collections.abc.Mapping, collections.abc.MutableMapping})


def _resolve(arg: Any, module_name: str, owner: str) -> Any:
    """Resolve a string or ForwardRef annotation (Any if it can't be); other annotations stay as they are."""
    return resolve_or_any(arg, module_name, owner) if isinstance(arg, str | ForwardRef) else arg


def _bound_owner(type_var: TypeVar) -> str:
    return f"the bound of TypeVar {type_var.__name__}"


def _type_arg_class(arg: Any, module_name: str, owner: str) -> Any:
    arg = _resolve(arg, module_name, owner)
    if arg is None:
        return types.NoneType
    if arg is Any:
        return object
    return get_origin(arg) or arg  # Function[Any] -> Function


def _type_arg_classes(arg: Any) -> tuple[Any, ...]:
    """Return the classes type[arg] stands for: a TypeVar's constraints or bound (else object), or arg itself."""
    if isinstance(arg, TypeVar):
        classes = arg.__constraints__ or (arg.__bound__ or object,)
        owner = _bound_owner(arg)
        return tuple(_type_arg_class(klass, arg.__module__, owner) for klass in _flatten_unions(classes))
    return tuple(_type_arg_class(klass, "", "a type[...] annotation") for klass in _flatten_unions((arg,)))


def _type_var_annotation(type_var: TypeVar) -> Any:
    """Return what a plain TypeVar stands for: the union of its constraints, its bound, or Any."""
    classes = type_var.__constraints__ or (type_var.__bound__ or Any,)
    resolved = [_resolve(c, type_var.__module__, _bound_owner(type_var)) for c in classes]
    return Union[tuple(resolved)]  # noqa: UP007  Union of a tuple; a single member stays itself


def _type_var_predicate(type_var: TypeVar) -> Predicate[Any]:
    """Return a predicate for a value within T's bound or constraints (binding T to other arguments is #258)."""
    if type_var.__constraints__:
        union = _type_var_annotation(type_var)
        constraints = get_args(union) if get_origin(union) in union_origins else (union,)
        return reduce(ConstrainedTypeVarPredicate, [annotation_to_predicate(c) for c in constraints])
    if type_var.__bound__ is None:
        return FreeTypeVarPredicate()
    return annotation_to_predicate(_type_var_annotation(type_var))


# Random predicates of depth 10 can be so large that generating values for them takes seconds
_MAX_PREDICATE_DEPTH: Final = 5


# typing.NamedTuple and typing.TypedDict are functions at runtime: issubclass() and __subclasses__() reject them
_named_tuple_class_p: Final[Predicate[Any]] = fn_p(is_named_tuple_class, generate_true_fn=random_named_tuple_classes)


def _is_typed_dict_class(klass: object) -> bool:
    # typing.is_typeddict doesn't recognize typing_extensions.TypedDict classes before Python 3.14
    return isinstance(klass, type) and issubclass(klass, dict) and hasattr(klass, "__required_keys__")


_typed_dict_class_p: Final[Predicate[Any]] = fn_p(_is_typed_dict_class, generate_true_fn=random_typed_dict_classes)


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


def _io_predicate(annotation: Any) -> Predicate[Any] | None:
    # typing.IO classes are for type checkers only: io.BytesIO() isn't an instance of typing.IO, but is an io.IOBase
    if annotation is BinaryIO or annotation == IO[bytes]:
        return is_instance_p(io.IOBase) & ~is_instance_p(io.TextIOBase)  # SpooledTemporaryFile isn't BufferedIOBase
    if annotation is TextIO or annotation == IO[str]:
        return is_instance_p(io.TextIOBase)
    if annotation is IO or get_origin(annotation) is IO:
        return is_instance_p(io.IOBase)
    return None


# The TypedDict classes and PEP 695 aliases being expanded further up the call stack, to stop recursive ones. A
# ContextVar, so threads and async tasks don't see each other's entries.
_in_progress: ContextVar[frozenset[object]] = ContextVar("in_progress", default=frozenset())


@contextmanager
def _expanding(key: object) -> Iterator[None]:
    token = _in_progress.set(_in_progress.get() | {key})
    try:
        yield
    finally:
        _in_progress.reset(token)


def _typed_dict_keys(klass: type, hints: Mapping[str, Any]) -> tuple[set[str], set[str]]:
    # Under `from __future__ import annotations` the class can't see NotRequired[...] in its string annotations, so
    # __required_keys__ lists those keys as required; read Required / NotRequired from the resolved hints instead
    optional = set(getattr(klass, "__optional_keys__", frozenset()))
    optional |= {key for key, hint in hints.items() if get_origin(hint) is NotRequired}
    optional -= {key for key, hint in hints.items() if get_origin(hint) is Required}
    return set(hints) - optional, optional


def _typed_dict_predicate(klass: type) -> Predicate[Any]:
    # ponytail: extra keys are rejected (like a dict literal for a type checker); a TypedDict subtype passed for its
    # base would fail. A recursive reference (children: list["Node"]) is only checked to be a dict.
    if klass in _in_progress.get():
        return is_dict_p
    with _expanding(klass):
        required, optional = _typed_dict_keys(klass, class_hints(klass, include_extras=True))
        hints = class_hints(klass)  # without Required / NotRequired / Annotated
        predicates = {key: annotation_to_predicate(hint) for key, hint in hints.items()}
    return is_struct_p(
        required={key: predicates[key] for key in required}, optional={key: predicates[key] for key in optional}
    )


def _unwrap_alias(annotation: Any) -> Any:
    """Return the type behind NewType and PEP 695 `type` aliases, which isinstance() can't check.

    Annotated is left as it is: annotation_to_predicate reads its metadata.
    """
    match annotation:
        case NewType():
            return _unwrap_alias(annotation.__supertype__)
        case TypeAliasType():
            return _unwrap_alias(annotation.__value__)
        case _ if isinstance(get_origin(annotation), TypeAliasType):
            # A generic alias such as G[int] with `type G[T] = list[T]`
            alias = get_origin(annotation)
            return _unwrap_alias(alias.__value__[get_args(annotation)] if alias.__type_params__ else alias.__value__)
        case _:
            return annotation


def _simple_predicate(annotation: Any) -> Predicate[Any] | None:
    """Return the predicate for an annotation that is a single, non-generic type, e.g. None, Any, float or a TypeVar."""
    if annotation is None or annotation is types.NoneType:
        return is_none_p
    if _is_typed_dict_class(annotation):
        # isinstance() rejects TypedDicts; check keys and values instead (#283)
        return _typed_dict_predicate(annotation)
    if annotation in (Any, object):
        return always_true_p  # every value is an object
    if type(annotation) is TypeVar:
        return _type_var_predicate(annotation)
    if annotation in (Never, NoReturn):
        return always_false_p  # no value inhabits Never
    if annotation is LiteralString:
        return is_str_p  # literal-ness is not observable at runtime
    if annotation is float:
        return is_instance_p(float, int)  # PEP 484 numeric tower: int is acceptable for float
    if annotation is complex:
        return is_instance_p(complex, float, int)
    return _io_predicate(annotation)


def _special_form_predicate(annotation: Any) -> Predicate[Any] | None:
    """Return the predicate for Predicate[Any], TypeGuard/TypeIs, unions, Literal and type[X]."""
    origin, args = get_origin(annotation), get_args(annotation)
    if origin is Predicate and args == (Any,):
        # generates predicates that can be applied to a value of any type
        return is_predicate_of_p(Any, _MAX_PREDICATE_DEPTH)
    if origin in _type_narrowing_origins:
        return always_true_p  # TypeGuard/TypeIs is bool at runtime
    if origin in union_origins:
        return reduce(or_p, [annotation_to_predicate(t) for t in args])
    if origin is Literal:
        return in_p(args)
    if origin is type and args:
        # A subclass of X; for a TypeVar its bound or constraints (binding T to other arguments is #258)
        return is_instance_p(type) & type_arg_predicate(args[0])
    return None


def _item_predicate(args: tuple[Any, ...]) -> Predicate[Any]:
    (item_type,) = args
    return annotation_to_predicate(item_type)


def _key_value_predicates(args: tuple[Any, ...]) -> tuple[Predicate[Any], Predicate[Any]]:
    key_type, value_type = args
    return annotation_to_predicate(key_type), annotation_to_predicate(value_type)


def _dict_of_p(args: tuple[Any, ...]) -> Predicate[Any]:
    # is_dict_of_p rejects {}, but dict[K, V] includes the empty dict
    return is_empty_p | is_dict_of_p(_key_value_predicates(args))


def _tuple_predicate(annotation: Any, args: tuple[Any, ...]) -> Predicate[Any] | None:
    match args:
        case () if annotation is not Tuple:  # tuple[()]; bare typing.Tuple also has no args
            return is_tuple_p & is_empty_p
        case (item_type, types.EllipsisType()):
            return is_tuple_p & all_p(annotation_to_predicate(item_type))
        case (_, *_):
            return is_tuple_of_p(*[annotation_to_predicate(t) for t in args])
    return None


_ITEM_CONTAINERS: Mapping[type, Callable[[Predicate[Any]], Predicate[Any]]] = {
    list: is_list_of_p,
    set: is_set_of_p,
    frozenset: is_frozenset_of_p,
}


def _collection_predicate(annotation: Any) -> Predicate[Any] | None:
    """Return the predicate for a generic collection: list, set, dict, abstract collections, tuple and the like."""
    origin, args = get_origin(annotation), get_args(annotation)
    if origin in _ITEM_CONTAINERS:
        return _ITEM_CONTAINERS[origin](_item_predicate(args))
    if origin is dict:
        return is_dict_p & _dict_of_p(args)
    if origin in _item_collection_origins:
        return is_instance_p(annotation) & all_p(_item_predicate(args))
    if origin in _mapping_origins:
        return is_instance_p(annotation) & _dict_of_p(args)
    if sys.version_info >= (3, 15) and origin is frozendict:  # noqa: F821
        return is_frozendict_of_p(_key_value_predicates(args))
    return _tuple_predicate(annotation, args) if origin is tuple else None


def _alias_of(annotation: Any) -> TypeAliasType | None:
    """Return the PEP 695 alias behind `Alias` or `Alias[int]`, else None."""
    alias = annotation if isinstance(annotation, TypeAliasType) else get_origin(annotation)
    return alias if isinstance(alias, TypeAliasType) else None


def annotation_to_predicate(annotation: Any) -> Predicate[Any]:
    alias = _alias_of(annotation)
    if alias is None:
        return _annotation_to_predicate(annotation)
    if alias in _in_progress.get():
        # ponytail: a recursive alias (type Tree = list[Tree] | int) is checked one level deep, its inner occurrence
        # accepts any value; recur_p could check it to full depth
        return always_true_p
    with _expanding(alias):
        return _annotation_to_predicate(annotation)


def _annotation_to_predicate(annotation: Any) -> Predicate[Any]:
    resolved = _unwrap_alias(annotation)
    if get_origin(resolved) is Annotated:
        # The type plus its annotated-types constraints, e.g. Annotated[int, Gt(0)] -> is_int_p & gt_p(0) (#384)
        constraints = chain.from_iterable(map(constraint_predicates, resolved.__metadata__))
        return reduce(and_, constraints, annotation_to_predicate(resolved.__origin__))
    stages = (_simple_predicate, _special_form_predicate, _collection_predicate)
    found = first_true((stage(resolved) for stage in stages), pred=lambda predicate: predicate is not None)
    return found if found is not None else is_instance_p(resolved)


def get_return_predicate(sig: Signature) -> Predicate[Any]:
    return annotation_to_predicate(sig.return_annotation)


def exercise_param_predicate(param: Parameter) -> Predicate[Any]:
    """Return the predicate exercise generates arguments from, when the spec doesn't name the parameter.

    A plain **kwargs gets no keywords: it's almost always forwarded to a callee with a fixed set of keywords, so random
    names only make the callee fail (#306). Name it in the spec to generate keywords. **kwargs: Unpack[TD] keeps its
    keywords, since TD lists them.
    """
    if param.kind == Parameter.VAR_KEYWORD and get_origin(param.annotation) is not Unpack:
        return eq_p({})  # yields {} forever; is_dict_p & is_empty_p would run out after one
    if (
        get_origin(param.annotation) is Predicate
        and isinstance(klass := first(get_args(param.annotation), None), type)
        and klass is not Any
    ):
        # generates predicates that can evaluate a klass, unlike is_predicate_p
        return is_predicate_of_p(klass, _MAX_PREDICATE_DEPTH)
    return param_predicate(param)


def param_predicate(param: Parameter) -> Predicate[Any]:
    if param.kind == Parameter.VAR_KEYWORD and get_origin(param.annotation) is Unpack:
        # **kwargs: Unpack[TD] (PEP 692): the kwargs dict itself must match TD, not each of its values (#343)
        return annotation_to_predicate(first(get_args(param.annotation)))
    predicate = annotation_to_predicate(param.annotation)
    match param.kind:
        case Parameter.VAR_POSITIONAL:
            return all_p(predicate)
        case Parameter.VAR_KEYWORD:
            return is_dict_p & (is_empty_p | is_dict_of_p((is_str_p, predicate)))
        case _:
            return predicate
