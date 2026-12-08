import collections.abc
import contextlib
import inspect
import io
import random
import sys
import types
import warnings
from collections import Counter
from collections.abc import AsyncIterable, AsyncIterator, Callable, Iterable, Iterator, Mapping, Sequence
from contextlib import AbstractAsyncContextManager, AbstractContextManager
from functools import partial, reduce
from inspect import Parameter, Signature, isasyncgenfunction, isgeneratorfunction, isroutine, signature
from itertools import islice, product, repeat, takewhile
from operator import and_, itemgetter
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
    get_type_hints,
)

from more_itertools import first, first_true, map_reduce, take

from predicate import all_p, always_false_p, always_true_p, generate_true, is_instance_p
from predicate.dict_of_predicate import is_dict_of_p
from predicate.eq_predicate import eq_p
from predicate.explain import explain
from predicate.frozendict_of_predicate import is_frozendict_of_p
from predicate.frozenset_of_predicate import is_frozenset_of_p
from predicate.function_predicate import fn_p
from predicate.ge_predicate import ge_p
from predicate.generator.helpers import random_named_tuple_classes, random_typed_dict_classes
from predicate.has_length_predicate import is_empty_p
from predicate.implies import implies
from predicate.in_predicate import in_p
from predicate.is_instance_predicate import is_dict_p, is_str_p, is_tuple_p
from predicate.is_named_tuple_predicate import is_named_tuple_class
from predicate.is_none_predicate import is_none_p
from predicate.is_predicate_of_p import IsPredicateOfPredicate, is_predicate_of_p
from predicate.is_subclass_predicate import is_subclass_p
from predicate.list_of_predicate import is_list_of_p
from predicate.or_predicate import or_p
from predicate.predicate import Predicate
from predicate.result import Error, Ok, Result, collect, unwrap
from predicate.set_of_predicate import is_set_of_p
from predicate.spec.annotated_constraints import constraint_predicates
from predicate.spec.spec import (
    ExerciseItem,
    InvalidSpecError,
    Spec,
    SpecResult,
    SpecViolationError,
    UnresolvedAnnotationWarning,
)
from predicate.spec.type_checking import (
    imported_namespace,
    imported_namespace_for_module,
    resolve_forward_ref,
    type_checking_namespace,
)
from predicate.struct_predicate import is_struct_p
from predicate.tuple_of_predicate import is_tuple_of_p
from predicate.type_var_predicate import ConstrainedTypeVarPredicate, FreeTypeVarPredicate

_type_narrowing_origins: frozenset[Any] = frozenset({TypeGuard})
if sys.version_info >= (3, 13):  # pragma: no cover
    from typing import TypeIs

    _type_narrowing_origins |= {TypeIs}

_union_origins: frozenset[Any] = frozenset({Union, types.UnionType})

# Abstract collections whose single type argument is the item type; typing.Sequence etc. have the same origins
_item_collection_origins: frozenset[Any] = frozenset(
    {
        collections.abc.Collection,
        collections.abc.MutableSequence,
        collections.abc.MutableSet,
        collections.abc.Reversible,
        collections.abc.Sequence,
        collections.abc.Set,
    }
)
_mapping_origins: frozenset[Any] = frozenset({collections.abc.Mapping, collections.abc.MutableMapping})


def _signature(f: Callable[..., Any]) -> Signature:
    if sys.version_info >= (3, 14):  # pragma: no cover
        from annotationlib import Format

        # On 3.14 annotations are evaluated lazily, so a name that only exists under TYPE_CHECKING raises here too
        return signature(f, annotation_format=Format.FORWARDREF)
    return signature(f)  # pragma: no cover


def _forward_refs(hint: Any) -> Iterator[ForwardRef]:
    # Also nested ones, e.g. int | ForwardRef("Fraction") from an alias in another module
    if isinstance(hint, ForwardRef):
        yield hint
    for arg in get_args(hint):
        yield from _forward_refs(arg)


def _type_hints(owner: Callable[..., Any], localns: Mapping[str, Any]) -> Mapping[str, Any]:
    if sys.version_info >= (3, 14):  # pragma: no cover
        from annotationlib import Format

        # include_extras keeps Annotated[T, ...]: its annotated-types constraints are checked too (#384)
        hints = get_type_hints(owner, localns=localns, format=Format.FORWARDREF, include_extras=True)
        # Names that are still unresolved raise NameError here; resolved_signature then falls back per annotation
        for ref in (ref for hint in hints.values() for ref in _forward_refs(hint)):
            ref.evaluate(locals=localns)
        return hints
    return get_type_hints(owner, localns=localns, include_extras=True)  # pragma: no cover


def _hint_or_any(owner: Callable[..., Any], name: str, raw: Any, localns: Mapping[str, Any]) -> Mapping[str, Any]:
    probe = types.FunctionType(_empty_code, dict(getattr(inspect.unwrap(owner), "__globals__", {})), name)
    probe.__annotations__ = {name: raw}  # a function with just this one annotation
    probe.__module__ = owner.__module__
    try:
        return _type_hints(probe, localns)
    except (NameError, TypeError, AttributeError) as e:
        _warn_unresolved(owner, name, e)
        return {name: Any}


def _hints_or_any(owner: Callable[..., Any], localns: Mapping[str, Any]) -> Mapping[str, Any]:
    """Resolve each annotation on its own; one that can't be evaluated at runtime becomes Any, with a warning (#292)."""
    resolved = (_hint_or_any(owner, name, raw, localns) for name, raw in _raw_annotations(owner).items())
    return {name: hint for hints in resolved for name, hint in hints.items()}


def _warn_unresolved(owner: Callable[..., Any], name: str, error: Exception) -> None:
    message = f"Annotation of {name!r} in {owner.__qualname__} can't be evaluated at runtime ({error}); treated as Any"
    _warn(message, getattr(inspect.unwrap(owner), "__code__", None), owner.__module__)


def _warn(message: str, code: types.CodeType | None, module: str) -> None:
    # Attributed to the function's own source line; the registry makes the default filter show it once per message
    warnings.warn_explicit(
        message,
        UnresolvedAnnotationWarning,
        filename=code.co_filename if code else module,
        lineno=code.co_firstlineno if code else 0,
        module=module,
        registry=_unresolved_warning_registry,
    )


_unresolved_warning_registry: dict[str | tuple[str, type[Warning], int], int] = {}


def _raw_annotations(owner: Callable[..., Any]) -> Mapping[str, Any]:
    if sys.version_info >= (3, 14):  # pragma: no cover
        from annotationlib import Format, get_annotations

        # Reading __annotations__ evaluates them on 3.14; FORWARDREF keeps unresolvable ones as ForwardRef
        return dict(get_annotations(owner, format=Format.FORWARDREF))
    return dict(getattr(owner, "__annotations__", {}))  # pragma: no cover


def _empty() -> None: ...


_empty_code = _empty.__code__


def is_context_manager_function(f: object) -> bool:
    # contextlib doesn't mark the function, but __wrapped__ is the (async) generator function it decorated. Other
    # decorators (singledispatch, functools.wraps) set __wrapped__ too, so also require the wrapper to come from contextlib
    wrapped = getattr(f, "__wrapped__", None)
    return (
        (isgeneratorfunction(wrapped) or isasyncgenfunction(wrapped))
        and not (isgeneratorfunction(f) or isasyncgenfunction(f))
        and getattr(getattr(f, "__code__", None), "co_filename", None) == contextlib.__file__
    )


def _imported_hints(owner: Callable[..., Any]) -> Mapping[str, Any]:
    # A quoted name inside an alias imported from another module, e.g. Union["DataTypeClass", ...] (#333)
    try:
        return _type_hints(owner, imported_namespace(owner))
    except (NameError, TypeError, AttributeError):
        return _hints_or_any(owner, imported_namespace(owner))


def _resolved_hints(owner: Callable[..., Any]) -> Mapping[str, Any]:
    # Names the module only imports under `if TYPE_CHECKING:` are re-imported into localns
    try:
        return _type_hints(owner, type_checking_namespace(owner))
    except NameError:
        return _imported_hints(owner)
    except (TypeError, AttributeError):
        # e.g. classmethod[Any, Any, Any]: only subscriptable for type checkers before 3.14
        return _hints_or_any(owner, imported_namespace(owner))


def resolved_signature(f: Callable[..., Any]) -> Signature:
    # get_type_hints also resolves nested string annotations, e.g. x: "str" under `from __future__ import annotations`
    sig = _signature(f)
    # Python < 3.14 get_type_hints rejects callable instances, so read the hints from their __call__
    owner = f if isroutine(f) else type(f).__call__
    hints = _resolved_hints(owner)
    parameters = [p.replace(annotation=hints.get(name, p.annotation)) for name, p in sig.parameters.items()]
    ret = hints.get("return", sig.return_annotation)
    if is_context_manager_function(f):
        # The annotation describes the undecorated generator; the decorated function returns a context manager (#326)
        is_async = isasyncgenfunction(getattr(f, "__wrapped__", None))
        ret = AbstractAsyncContextManager if is_async else AbstractContextManager
    return sig.replace(parameters=parameters, return_annotation=ret)


def _resolve_or_any(ref: str | ForwardRef, module_name: str, owner: str) -> Any:
    try:
        return resolve_forward_ref(ref, module_name)
    except (NameError, TypeError, AttributeError) as e:
        # e.g. a TypeVar bound to a class that only exists under TYPE_CHECKING
        text = ref.__forward_arg__ if isinstance(ref, ForwardRef) else ref
        _warn(f"{text!r} in {owner} can't be evaluated at runtime ({e}); treated as Any", None, module_name)
        return Any


def _type_arg_class(arg: Any, module_name: str, owner: str) -> Any:
    if isinstance(arg, str | ForwardRef):
        arg = _resolve_or_any(arg, module_name, owner)
    if arg is None:
        return types.NoneType
    if arg is Any:
        return object
    return get_origin(arg) or arg  # Function[Any] -> Function


def _type_arg_classes(arg: Any) -> tuple[Any, ...]:
    """Return the classes type[arg] stands for: a TypeVar's constraints or bound (else object), or arg itself."""
    if isinstance(arg, TypeVar):
        classes = arg.__constraints__ or (arg.__bound__ or object,)
        owner = f"the bound of TypeVar {arg.__name__}"
        return tuple(_type_arg_class(klass, arg.__module__, owner) for klass in _flatten_unions(classes))
    return tuple(_type_arg_class(klass, "", "a type[...] annotation") for klass in _flatten_unions((arg,)))


def _type_var_annotation(type_var: TypeVar) -> Any:
    """Return what a plain TypeVar stands for: the union of its constraints, its bound, or Any."""
    classes = type_var.__constraints__ or (type_var.__bound__ or Any,)
    resolved = [
        _resolve_or_any(c, type_var.__module__, f"the bound of TypeVar {type_var.__name__}")
        if isinstance(c, str | ForwardRef)
        else c
        for c in classes
    ]
    return Union[tuple(resolved)]  # noqa: UP007  Union of a tuple; a single member stays itself


def _type_var_predicate(type_var: TypeVar) -> Predicate[Any]:
    """Return a predicate for a value within T's bound or constraints (binding T to other arguments is #258)."""
    if type_var.__constraints__:
        union = _type_var_annotation(type_var)
        constraints = get_args(union) if get_origin(union) in _union_origins else (union,)
        return reduce(ConstrainedTypeVarPredicate, [annotation_to_predicate(c) for c in constraints])
    if type_var.__bound__ is None:
        return FreeTypeVarPredicate()
    return annotation_to_predicate(_type_var_annotation(type_var))


# typing.NamedTuple and typing.TypedDict are functions at runtime: issubclass() and __subclasses__() reject them
# Random predicates of depth 10 can be so large that generating values for them takes seconds
_MAX_PREDICATE_DEPTH: Final = 5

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
        if get_origin(klass) in _union_origins:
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


_typed_dicts_in_progress: set[type] = set()


def _typed_dict_keys(klass: type, hints: Mapping[str, Any]) -> tuple[set[str], set[str]]:
    # Under `from __future__ import annotations` the class can't see NotRequired[...] in its string annotations, so
    # __required_keys__ lists those keys as required; read Required / NotRequired from the resolved hints instead
    optional = set(klass.__optional_keys__)  # type: ignore[attr-defined]
    optional |= {key for key, hint in hints.items() if get_origin(hint) is NotRequired}
    optional -= {key for key, hint in hints.items() if get_origin(hint) is Required}
    return set(hints) - optional, optional


def class_hints(klass: type, include_extras: bool = False) -> Mapping[str, Any]:
    """Return the field annotations of a TypedDict or NamedTuple; ones that can't be evaluated become Any (#292)."""
    localns = type_checking_namespace(klass)
    try:
        return get_type_hints(klass, localns=localns, include_extras=include_extras)
    except (NameError, TypeError, AttributeError):
        module = sys.modules.get(klass.__module__)
        globalns = {**imported_namespace_for_module(klass.__module__), **(vars(module) if module else {})}
        return {
            name: _class_hint(klass, name, raw, {**globalns, **localns}, include_extras)
            for name, raw in _raw_annotations(klass).items()
        }


def _class_hint(klass: type, name: str, raw: Any, namespace: dict[str, Any], include_extras: bool) -> Any:
    probe = types.SimpleNamespace(__annotations__={name: raw}, __module__=klass.__module__, __mro__=())
    try:
        return get_type_hints(probe, globalns=namespace, include_extras=include_extras)[name]
    except (NameError, TypeError, AttributeError) as e:
        _warn(
            f"Annotation of field {name!r} in {klass.__qualname__} can't be evaluated at runtime ({e}); treated as Any",
            None,
            klass.__module__,
        )
        return Any


def _typed_dict_predicate(klass: type) -> Predicate[Any]:
    # ponytail: extra keys are rejected (like a dict literal for a type checker); a TypedDict subtype passed for its
    # base would fail. A recursive reference (children: list["Node"]) is only checked to be a dict.
    if klass in _typed_dicts_in_progress:
        return is_dict_p
    _typed_dicts_in_progress.add(klass)
    try:
        required, optional = _typed_dict_keys(klass, class_hints(klass, include_extras=True))
        hints = class_hints(klass)  # without Required / NotRequired / Annotated
        predicates = {key: annotation_to_predicate(hint) for key, hint in hints.items()}
    finally:
        _typed_dicts_in_progress.discard(klass)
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
    if origin in _union_origins:
        return reduce(or_p, [annotation_to_predicate(t) for t in args])
    if origin is Literal:
        return in_p(args)
    if origin is type and args:
        # A subclass of X; for a TypeVar its bound or constraints (binding T to other arguments is #258)
        return is_instance_p(type) & type_arg_predicate(args[0])
    return None


def _dict_of_p(key_type: Any, value_type: Any) -> Predicate[Any]:
    # is_dict_of_p rejects {}, but dict[K, V] includes the empty dict
    return is_empty_p | is_dict_of_p((annotation_to_predicate(key_type), annotation_to_predicate(value_type)))


_ITEM_CONTAINERS: Mapping[Any, Callable[[Predicate[Any]], Predicate[Any]]] = {
    list: is_list_of_p,
    set: is_set_of_p,
    frozenset: is_frozenset_of_p,
}


def _collection_predicate(annotation: Any) -> Predicate[Any] | None:
    """Return the predicate for a generic collection: list, set, dict, abstract collections, tuple and the like."""
    origin, args = get_origin(annotation), get_args(annotation)
    if origin in _ITEM_CONTAINERS:
        (item_type,) = args
        return _ITEM_CONTAINERS[origin](annotation_to_predicate(item_type))
    if origin is dict:
        return is_dict_p & _dict_of_p(*args)
    if origin in _item_collection_origins:
        (item_type,) = args
        return is_instance_p(annotation) & all_p(annotation_to_predicate(item_type))
    if origin in _mapping_origins:
        return is_instance_p(annotation) & _dict_of_p(*args)
    if sys.version_info >= (3, 15) and origin is frozendict:  # noqa: F821
        key_type, value_type = args
        return is_frozendict_of_p((annotation_to_predicate(key_type), annotation_to_predicate(value_type)))
    if origin is tuple:
        match args:
            case () if annotation is not Tuple:  # tuple[()]; bare typing.Tuple also has no args
                return is_tuple_p & is_empty_p
            case (item_type, types.EllipsisType()):
                return is_tuple_p & all_p(annotation_to_predicate(item_type))
            case (_, *_):
                return is_tuple_of_p(*[annotation_to_predicate(t) for t in args])
    return None


def annotation_to_predicate(annotation: Any) -> Predicate[Any]:
    resolved = _unwrap_alias(annotation)
    if get_origin(resolved) is Annotated:
        # The type plus its annotated-types constraints, e.g. Annotated[int, Gt(0)] -> is_int_p & gt_p(0) (#384)
        constraints = [predicate for item in resolved.__metadata__ for predicate in constraint_predicates(item)]
        return reduce(and_, constraints, annotation_to_predicate(resolved.__origin__))
    stages = (_simple_predicate, _special_form_predicate, _collection_predicate)
    found = first_true((stage(resolved) for stage in stages), pred=lambda predicate: predicate is not None)
    return found if found is not None else is_instance_p(resolved)


def get_return_predicate(sig: Signature) -> Predicate[Any]:
    return annotation_to_predicate(sig.return_annotation)


def ret_name(spec: Spec) -> str:
    return spec.get("ret_name", "ret")


def check_ret_name(sig: Signature, spec: Spec) -> Result[None, InvalidSpecError]:
    if "fn" in spec and (name := ret_name(spec)) in sig.parameters:
        msg = f"Parameter '{name}' clashes with the fn return value name, set 'ret_name' in the spec"
        return Error(InvalidSpecError(msg))
    return Ok(None)


def _check_parameters_in_signature(
    parameters: Mapping[str, Predicate[Any]], sig: Signature
) -> Result[Mapping[str, Predicate[Any]], InvalidSpecError]:
    if (key := first((key for key in parameters if key not in sig.parameters), None)) is not None:
        return Error(InvalidSpecError(f"Parameter '{key}' not in function signature"))
    return Ok(parameters)


def _validate_args(f: Callable[..., Any], spec: Spec) -> Result[Mapping[str, Predicate[Any]], InvalidSpecError]:
    # Copy, so filling in annotation predicates doesn't change the caller's spec
    parameters = dict(spec["args"])
    sig = resolved_signature(f)

    return check_ret_name(sig, spec).and_then(lambda _: _check_parameters_in_signature(parameters, sig))


def get_return_spec(f: Callable[..., Any], spec: Spec) -> SpecResult:
    if not spec.get("ret"):
        sig = resolved_signature(f)

        if sig.return_annotation == sig.empty:
            return Error(InvalidSpecError("Return annotation not in spec"))
        return Ok({**spec, "ret": annotation_to_predicate(sig.return_annotation)})
    return Ok(spec)


def check_signature_against_spec(f: Callable[..., Any], spec: Spec) -> SpecResult:
    sig = resolved_signature(f)
    check_parameters = partial(_check_parameters, sig)
    with_return_spec = partial(_with_return_spec, f, spec)

    return _validate_args(f, spec).and_then(check_parameters).and_then(with_return_spec)


def _with_return_spec(f: Callable[..., Any], spec: Spec, args: Mapping[str, Predicate[Any]]) -> SpecResult:
    return get_return_spec(f, spec).and_then(partial(_with_args, args))


def _with_args(args: Mapping[str, Predicate[Any]], spec: Spec) -> SpecResult:
    return Ok({**spec, "args": args})


def needs_spec_predicate(parameter: Parameter) -> bool:
    """Return True if the annotation doesn't constrain the parameter, so a spec has to name it."""
    annotation = parameter.annotation
    return annotation == parameter.empty or type(annotation) is TypeVar


def _bound_predicates(parameter: Parameter) -> Iterator[Predicate[Any]]:
    """Yield the predicate of the parameter for every way bind_shared_type_vars can bind its free TypeVars.

    A TypeVar the parameter shares with another one is bound, one it doesn't share stays free: None means unbound.
    """
    type_vars = [tv for tv in set(_type_vars(parameter.annotation)) if _is_free(tv)]
    for types_ in product((None, *_SHARED_TYPE_VAR_CHOICES), repeat=len(type_vars)):
        bindings = {tv: t for tv, t in zip(type_vars, types_, strict=True) if t is not None}
        yield param_predicate(parameter.replace(annotation=_substitute(parameter.annotation, bindings)))


def _narrows_annotation(spec_p: Predicate[Any], parameter: Parameter) -> bool:
    if isinstance(spec_p, IsPredicateOfPredicate):  # the predicate for Predicate[X], see exercise_param_predicate
        return get_origin(parameter.annotation) is Predicate
    # implies() can't compare generic aliases such as Iterable[int] and Iterable[T], so also accept a bound annotation
    # Also accept what exercise derives itself: for **kwargs it is eq_p({}), which implies() can't compare to the annotation
    return (
        bool(implies(spec_p, param_predicate(parameter)))
        or spec_p in _bound_predicates(parameter)
        or spec_p == exercise_param_predicate(parameter)
    )


def _check_parameters(
    sig: Signature, parameters: Mapping[str, Predicate[Any]]
) -> Result[Mapping[str, Predicate[Any]], InvalidSpecError]:
    return collect({key: _check_parameter(key, parameter, parameters) for key, parameter in sig.parameters.items()})


def _check_parameter(
    key: str, parameter: Parameter, parameters: Mapping[str, Predicate[Any]]
) -> Result[Predicate[Any], InvalidSpecError]:
    """Return the predicate for the parameter: the one in the spec, or else the one derived from its annotation."""
    if key in parameters:
        if not needs_spec_predicate(parameter) and not _narrows_annotation(parameters[key], parameter):
            return Error(InvalidSpecError("Spec predicate is not a constrained annotation"))
        return Ok(parameters[key])
    if needs_spec_predicate(parameter):
        return Error(InvalidSpecError(f"Unannotated parameter '{key}' not in spec"))
    return Ok(exercise_param_predicate(parameter))


# ponytail: three candidate types; add more (e.g. bool, bytes) if the generators can build values and predicates for them
_SHARED_TYPE_VAR_CHOICES: Final = (int, str, float)


def _type_vars(annotation: object) -> Iterator[TypeVar]:
    if isinstance(annotation, TypeVar):
        yield annotation
    yield from (p for p in getattr(annotation, "__parameters__", ()) if isinstance(p, TypeVar))


def _is_free(type_var: TypeVar) -> bool:
    return not type_var.__constraints__ and type_var.__bound__ is None


def _substitute(annotation: Any, bindings: Mapping[TypeVar, type]) -> Any:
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
    users = Counter(tv for p in parameters.values() for tv in set(_type_vars(p.annotation)) if _is_free(tv))
    shared = [tv for tv, count in users.items() if count > 1]
    bindings = {tv: random.choice(_SHARED_TYPE_VAR_CHOICES) for tv in shared}  # noqa: S311
    return {
        key: p.replace(annotation=_substitute(p.annotation, bindings)) if bindings else p
        for key, p in parameters.items()
    }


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
        return is_predicate_of_p(
            klass, _MAX_PREDICATE_DEPTH
        )  # generates predicates that can evaluate a klass, unlike is_Predicate_p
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


_positional_kinds = (Parameter.POSITIONAL_ONLY, Parameter.POSITIONAL_OR_KEYWORD, Parameter.VAR_POSITIONAL)


def _positional_values(param: Parameter, arg: Any) -> Iterator[Any]:
    yield from arg if param.kind == Parameter.VAR_POSITIONAL else [arg]


def _keyword_items(param: Parameter, arg: Any) -> Iterator[tuple[str, Any]]:
    yield from arg.items() if param.kind == Parameter.VAR_KEYWORD else [(param.name, arg)]


def call_args(sig: Signature, value: Mapping[str, Any]) -> tuple[list[Any], dict[str, Any]]:
    # Leading parameters go positionally (in signature order) so *args and positional-only parameters bind correctly
    positional = list(
        takewhile(lambda param: param.name in value and param.kind in _positional_kinds, sig.parameters.values())
    )
    keyword = [param for param in list(sig.parameters.values())[len(positional) :] if param.name in value]
    args = [arg for param in positional for arg in _positional_values(param, value[param.name])]
    kwargs = dict(item for param in keyword for item in _keyword_items(param, value[param.name]))
    return args, kwargs


def _generate_with_pre_condition[T](
    candidates: Iterable[T], *, pre: Callable[..., bool], n: int
) -> Result[list[T], InvalidSpecError]:
    max_attempts = 100 * n
    filtered_candidates = (value for value in islice(candidates, max_attempts) if pre(**value))  # type: ignore[arg-type]
    values = take(n, filtered_candidates)
    if len(values) < n:
        return Error(InvalidSpecError(f"Could not generate values satisfying pre after {max_attempts} attempts"))
    return Ok(values)


def generate_values(spec: Spec, n: Annotated[int, ge_p(0)]) -> tuple[Any, ...]:
    parameters = spec["args"]
    return_p = spec.get("ret", always_true_p)  # ret is optional: without one any result will do
    if predicates := tuple(parameters.items()):
        candidates = generate_true(is_dict_of_p(*predicates))
        if pre := spec.get("pre"):
            values = unwrap(_generate_with_pre_condition(candidates, pre=pre, n=n))
        else:
            values = take(n, candidates)
    else:
        values = take(n, repeat({}))
    return return_p, values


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
    if origin in _union_origins:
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


def capture_old(spec: Spec, value: Mapping[str, Any]) -> Mapping[str, Any]:
    """Capture the spec's snapshots of the argument values, to be taken before the call (#238).

    An argument that isn't generated (e.g. a parameter left to its default) has nothing to snapshot.
    """
    return {name: capture(value[name]) for name, capture in spec.get("snapshot", {}).items() if name in value}


def _violation(message: object) -> Result[None, SpecViolationError]:
    return Error(SpecViolationError(f"Not conform spec: {message}"))


def verify_result(
    spec: Spec,
    return_p: Predicate[Any],
    value: Mapping[str, Any],
    result: Any,
    sig: Signature | None = None,
    old: Mapping[str, Any] | None = None,
) -> Result[None, SpecViolationError]:
    if not return_p(result):
        return _violation(explain(return_p, result))

    if sig is not None and (reason := type_var_failure(sig, value, result)):
        return _violation(reason)

    extra = {"old": old or {}} if spec.get("snapshot") else {}

    # Merged rather than spread into the call: a parameter named like the return value or old would be a duplicate
    # keyword. check_signature_against_spec rejects such a spec, so with a checked spec the merge changes nothing
    if (fn := spec.get("fn")) and not fn(**{**value, ret_name(spec): result, **extra}):
        return _violation(f"fn constraint failed for inputs {value} -> {result}")

    if fn_p := spec.get("fn_p"):
        fn_p_result = fn_p(**{**value, **extra})
        if not fn_p_result(result):
            return _violation(explain(fn_p_result, result))
    return Ok(None)


# ponytail: an item limit only. A generator that never yields hangs, like any exercised function that never returns
GENERATOR_ITEMS: Final = 100
"""How many items exercise takes from a (async) generator function's result: enough to run its body (#380)."""


def yield_predicate(f: Callable[..., Any]) -> Predicate[Any] | None:
    """Return the predicate for the items a (async) generator function yields, or None for any other function.

    T from Iterator[T], Iterable[T], Generator[T, S, R], AsyncIterator[T], ...; without a T, any item is fine.
    """
    if not (inspect.isgeneratorfunction(f) or inspect.isasyncgenfunction(f)):
        return None
    args = get_args(resolved_signature(f).return_annotation)
    return annotation_to_predicate(args[0]) if args else always_true_p


async def take_async[T](values: AsyncIterable[T], n: Annotated[int, ge_p(0)]) -> Sequence[T]:
    """Return the first n items of an async iterable, like take()."""
    items: list[T] = []
    iterator = aiter(values)
    while len(items) < n:  # checked before pulling an item, so n == 0 doesn't consume an endless iterable
        try:
            items.append(await anext(iterator))
        except StopAsyncIteration:
            break
    return items


def verify_items[T](
    item_p: Predicate[Any], value: Mapping[str, Any], items: Sequence[T]
) -> Result[None, SpecViolationError]:
    """Check the items a generator function yielded for the inputs in value."""
    items_p = all_p(item_p)
    if not items_p(items):
        return _violation(f"yielded {explain(items_p, items)} for inputs {value}")
    return Ok(None)


def verified_result(
    spec: Spec,
    return_p: Predicate[Any],
    item_p: Predicate[Any] | None,
    value: Mapping[str, Any],
    sig: Signature,
    old: Mapping[str, Any],
    result: Any,
    items: Sequence[Any] | None,
) -> Any:
    """Check an exercised call's result (or the items of a generator's) against the spec, and return what to yield."""
    unwrap(verify_result(spec, return_p, value, result, sig, old))
    if item_p is None or items is None:
        return result
    unwrap(verify_items(item_p, value, items))
    return items


def run_exercise(f: Callable[..., Any], target: Callable[..., Any], spec: Spec, n: int) -> Iterator[ExerciseItem]:
    """Call f with n generated inputs and check each result; target is what carries f's signature."""
    return_p, values = generate_values(spec, n)
    sig = resolved_signature(target)
    item_p = yield_predicate(target)

    for value in values:
        args, kwargs = call_args(sig, value)
        old = capture_old(spec, value)
        try:
            result = f(*args, **kwargs)
            # A generator's body only runs when it's iterated, so take its items here (#380)
            items = take(GENERATOR_ITEMS, result) if item_p is not None else None
        except Exception as exc:
            yield tuple(value.values()), unwrap(check_exception(spec, value, exc))
        else:
            yield tuple(value.values()), verified_result(spec, return_p, item_p, value, sig, old, result, items)


async def async_run_exercise(
    f: Callable[..., Any], target: Callable[..., Any], spec: Spec, n: int
) -> AsyncIterator[ExerciseItem]:
    """Call f like run_exercise does, for an async f."""
    return_p, values = generate_values(spec, n)
    sig = resolved_signature(target)
    item_p = yield_predicate(target)

    for value in values:
        args, kwargs = call_args(sig, value)
        old = capture_old(spec, value)
        try:
            if item_p is None:
                result = await f(*args, **kwargs)
                items = None
            else:
                # An async generator function isn't awaited: its items are taken, which runs its body (#380)
                result = f(*args, **kwargs)
                items = await take_async(result, GENERATOR_ITEMS)
        except Exception as exc:
            yield tuple(value.values()), unwrap(check_exception(spec, value, exc))
        else:
            yield tuple(value.values()), verified_result(spec, return_p, item_p, value, sig, old, result, items)


def check_exception(spec: Spec, value: Mapping[str, Any], exc: Exception) -> Result[Exception, Exception]:
    expected = spec.get("raises")
    if not expected:
        return Error(exc)
    if not isinstance(exc, expected):
        violation = SpecViolationError(
            f"Not conform spec: unexpected exception {type(exc).__name__} for inputs {value}"
        )
        violation.__cause__ = exc
        return Error(violation)
    return Ok(exc)


def is_unannotated_var_param(parameter: Parameter) -> bool:
    # Unannotated *args / **kwargs get no values: call_args then passes () and {}
    return parameter.annotation is parameter.empty and parameter.kind in (
        Parameter.VAR_POSITIONAL,
        Parameter.VAR_KEYWORD,
    )


def is_private_default_param(parameter: Parameter) -> bool:
    # `_re: Pattern = re.compile(...)`: an underscore plus a default means "don't pass this"; the default is used
    return parameter.name.startswith("_") and parameter.default is not parameter.empty


def is_skipped_param(parameter: Parameter) -> bool:
    """Parameters exercise generates no values for, so call_args leaves them out."""
    return is_unannotated_var_param(parameter) or is_private_default_param(parameter)


def no_spec_error(name: str, missing: str) -> InvalidSpecError:
    return InvalidSpecError(f"Cannot derive spec for '{name}': {missing}; pass a Spec or annotate it")


def _annotated_predicate(
    name: str, key: str, parameter: Parameter, make: Callable[[Parameter], Predicate[Any]]
) -> Result[Predicate[Any], InvalidSpecError]:
    if parameter.annotation == parameter.empty:
        return Error(no_spec_error(name, f"parameter '{key}' has no annotation"))
    return Ok(make(parameter))


def spec_from_signature(
    sig: Signature, name: str, param_predicate: Callable[[Parameter], Predicate[Any]]
) -> SpecResult:
    """Derive a spec from the annotations of sig; name is what an error calls the function or object."""
    if sig.return_annotation == sig.empty:
        return Error(no_spec_error(name, "missing return annotation"))

    parameters = bind_shared_type_vars({k: p for k, p in sig.parameters.items() if not is_skipped_param(p)})
    args = collect({k: _annotated_predicate(name, k, p, param_predicate) for k, p in parameters.items()})
    return args.and_then(lambda a: Ok({"args": a, "ret": get_return_predicate(sig)}))


def resolve_spec(f: Callable[..., Any], spec: Spec | None, derive: Callable[[], SpecResult]) -> SpecResult:
    """Return the spec checked against f's signature, or the one derived from its annotations if there is none."""
    return check_signature_against_spec(f, spec) if spec else derive()
