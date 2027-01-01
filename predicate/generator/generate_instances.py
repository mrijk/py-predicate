import ast
import gc
import inspect
import random
import re
from collections import Counter
from collections.abc import (
    AsyncGenerator,
    AsyncIterable,
    AsyncIterator,
    Awaitable,
    Callable,
    Collection,
    Generator,
    Iterable,
    Iterator,
    Mapping,
    MutableMapping,
    MutableSequence,
    MutableSet,
    Reversible,
    Sequence,
    Set,
)
from enum import Enum
from functools import reduce
from inspect import Parameter
from itertools import chain
from operator import or_
from pathlib import PurePath
from types import GenericAlias, NoneType, UnionType
from typing import (
    Any,
    Final,
    Protocol,
    SupportsAbs,
    SupportsBytes,
    SupportsComplex,
    SupportsFloat,
    SupportsIndex,
    SupportsInt,
    SupportsRound,
    TypeVar,
    cast,
    get_args,
    get_origin,
)

from more_itertools import (
    first,
)

from predicate.generator.generate_predicate import generate_predicate, predicate_type_registry
from predicate.generator.generate_true import generate_implements_protocol, generate_true
from predicate.generator.helpers import (
    accepted_kwargs,
    random_first_from_iterables,
    random_ints,
    random_named_tuple_instances,
    random_paths,
    random_predicates,
    random_supports,
)
from predicate.generator.random_stdlib import random_ast_nodes, random_enum_members, random_patterns
from predicate.generator.type_registry import get_type_registry
from predicate.implements_protocol_predicate import ImplementsProtocolPredicate, protocol_members
from predicate.is_named_tuple_predicate import is_named_tuple_class
from predicate.predicate import ConstrainedT, Predicate, SupportsComparison
from predicate.result import Error, Ok, Result
from predicate.spec.annotation import annotation_to_predicate, param_predicate, type_arg_predicate
from predicate.spec.hints import resolved_signature
from predicate.spec.type_vars import substitute_type_vars

_supports_protocols: Final = (
    SupportsAbs,
    SupportsBytes,
    SupportsComplex,
    SupportsFloat,
    SupportsIndex,
    SupportsInt,
    SupportsRound,
)


_abc_builtins: Final[dict[type, type[Collection[Any]]]] = {
    Collection: list,
    Iterable: list,  # only generated: checking items would consume an iterator argument (#372)
    Sequence: list,
    MutableSequence: list,
    Reversible: list,
    Set: set,
    MutableSet: set,
    Mapping: dict,
    MutableMapping: dict,
}


def _generate(annotation: Any) -> Iterator[Any]:
    yield from generate_true(annotation_to_predicate(annotation))


def _item_type(annotation: Any) -> Any:
    return first(get_args(annotation), Any)


def _random_wrapped[T](annotation: Any, wrap: Callable[[list[Any]], T]) -> Iterator[T]:
    """Return a fresh wrapper per generated list of the annotation's item type: Iterator[int] wraps a list[int].

    A new one each time, because an iterator can only be consumed once.
    """
    return map(wrap, _generate(GenericAlias(list, (_item_type(annotation),))))


def _generator_over[T](items: Iterable[T]) -> Iterator[T]:
    # A real generator, not iter(items): Generator[T, ...] yields T too and must be satisfied
    yield from items


async def _async_iterator[T](items: Iterable[T]) -> AsyncIterator[T]:
    for item in items:
        yield item


def _random_awaitables(annotation: Any) -> Iterator[Awaitable[Any]]:
    # Awaitable[T]: something that gives a generated T when awaited (#315)
    yield from (_Ready(value) for value in _generate(_item_type(annotation)))


class _Ready[T]:
    """An awaitable that resolves to its value at once.

    Not a coroutine: an unused coroutine warns 'coroutine was never awaited' when it's garbage collected, and exercise
    generates values it never uses. This one can also be awaited more than once.
    """

    def __init__(self, value: T) -> None:
        self.value = value

    def __await__(self) -> Generator[Any, None, T]:
        return self.value
        yield  # makes __await__ a generator, as await requires

    def __repr__(self) -> str:
        return f"awaitable({self.value!r})"


def _random_returning_callables(return_type: Any) -> Iterator[Callable[..., Any]]:
    # Callable[[A], R]: a function returning a fresh R on each call (#296); it accepts any arguments
    return_p = annotation_to_predicate(return_type)
    while True:
        yield _returning(generate_true(return_p))


def _returning(values: Iterator[Any]) -> Callable[..., Any]:
    def function(*_args: Any, **_kwargs: Any) -> Any:
        return next(values)

    return function


def _random_classes_with_metaclass(metaclass: type) -> Iterator[type]:
    """Return existing classes whose metaclass is metaclass, e.g. polars' data types for DataTypeClass (#357).

    A metaclass annotation means an existing class with that metaclass: calling the metaclass would create a new class.
    """
    # ponytail: only classes that already exist, found through gc, like the subclass walk for abstract classes (#355)
    classes = [obj for obj in gc.get_objects() if isinstance(obj, type) and isinstance(obj, metaclass)]
    # Base classes are often abstract in all but name (polars' DataType, NumericType), so prefer the leaves
    leaves = [
        klass
        for klass in classes
        if not inspect.isabstract(klass) and not any(isinstance(sub, metaclass) for sub in _all_subclasses(klass))
    ]
    candidates = leaves or classes
    if not candidates:
        raise ValueError(f"No generator found for {metaclass}: no class with this metaclass exists")
    while True:
        yield random.choice(candidates)


def _is_subclass(klass: Any, base: type) -> bool:
    """Return whether klass is a class that derives from base; unlike issubclass, anything else is just False."""
    return isinstance(klass, type) and issubclass(klass, base)


def _typed_generator(klass: Any, annotation: Any) -> Iterator[Any] | None:
    """Return a generator for callables, metaclasses, async types and unions, or None."""
    if klass is Callable and (args := get_args(annotation)) and args[-1] is not Any:
        return _random_returning_callables(args[-1])
    if _is_subclass(klass, type) and klass is not type:
        return _random_classes_with_metaclass(klass)
    if klass in (AsyncIterable, AsyncIterator, AsyncGenerator):
        return _random_wrapped(annotation, _async_iterator)  # a fresh async generator per list (#315)
    if klass is Awaitable:
        return _random_awaitables(annotation)
    if klass is UnionType:
        return _random_unions()
    return None


# ponytail: builtin classes only; more classes make the unions more varied, but they never need to be exotic
_union_members: Final = (bool, bytes, complex, dict, float, frozenset, int, list, NoneType, set, str, tuple)


def _random_unions() -> Iterator[UnionType]:
    """Return unions like int | str: at least two distinct classes, since int | int is just int."""
    while True:
        yield cast(UnionType, reduce(or_, random.sample(_union_members, random.randint(2, 4))))


def _family_generator(klass: Any, annotation: Any) -> Iterator[Any] | None:
    """Return a generator for a whole family of types (enums, paths, Supports* protocols, patterns, ...), or None."""
    if (values := _typed_generator(klass, annotation)) is not None:
        return values
    if _is_subclass(klass, Enum):
        return random_enum_members(klass)
    if _is_subclass(klass, PurePath):
        return random_paths(klass)
    if klass in _supports_protocols:
        return random_supports(klass)
    if klass is re.Pattern:
        return random_patterns(first(get_args(annotation), str))
    if is_named_tuple_class(klass):
        return random_named_tuple_instances(klass)
    if _is_subclass(klass, ast.AST):
        return random_ast_nodes(klass)
    return None


# A class built from its __init__ may need another such class as an argument, but not deeper than this
_MAX_CONSTRUCT_DEPTH: Final = 2
# Consecutive constructor failures before giving up on a class
_MAX_CONSTRUCT_ATTEMPTS: Final = 20
_construct_depth = 0


def _protocol_instances(protocol: Any) -> Iterator[Any]:
    """Return instances of generated classes that implement the protocol, as a protocol can't be instantiated."""
    implementations = generate_implements_protocol(ImplementsProtocolPredicate(protocol=protocol, args_match=True))
    return (implementation() for implementation in implementations)


def _constructed_instances(klass: Any, args: Sequence[Any] = ()) -> Iterator[Any]:
    """Return instances of a class built from its fully annotated __init__ (#305); the last resort for a class.

    The args are the type arguments of a generic class, as in Box[int]: they take the place of its type parameters.
    """
    if _is_protocol_class(klass):
        return _protocol_instances(klass)
    bindings = _type_var_bindings(klass, args)
    candidates = [
        # the arguments belong to klass itself, not to the subclasses that stand in for an abstract one
        (c, _bind(params, bindings) if c is klass else params)
        for c in _constructible_classes(klass)
        if (params := _init_params(c)) is not None
    ]
    if not candidates:
        raise ValueError(f"No generator found for {klass}")
    return _random_constructed(klass, candidates)


def _type_var_bindings(klass: Any, args: Sequence[Any]) -> dict[TypeVar, Any]:
    """Return the type arguments by the type parameter they fill in: for Box[int], T of Box is bound to int."""
    parameters = getattr(klass, "__parameters__", ())
    return {parameter: arg for parameter, arg in zip(parameters, args, strict=False) if isinstance(parameter, TypeVar)}


def _bind(params: list[Parameter], bindings: Mapping[TypeVar, Any]) -> list[Parameter]:
    return [param.replace(annotation=substitute_type_vars(param.annotation, bindings)) for param in params]


def _constructible_classes(klass: Any) -> list[Any]:
    # An abstract class can't be built itself, but its concrete subclasses may be (#354); protocols are left out.
    # A base class with subclasses is often abstract in all but name (e.g. sqlglot's Expr), so it's skipped too (#358)
    if isinstance(klass, type) and not getattr(klass, "_is_protocol", False):
        return _all_subclasses(klass) or [klass]
    return [klass]


def _all_subclasses(klass: type) -> list[type]:
    # ponytail: only subclasses that are already imported
    direct: list[type] = type.__subclasses__(klass)  # not klass.__subclasses__(): that is unbound for type itself
    return list(dict.fromkeys(chain(direct, *(_all_subclasses(subclass) for subclass in direct))))


def _init_params(klass: Any) -> list[Parameter] | None:
    """Return the __init__ parameters to generate, or None if the class can't be built from its annotations."""
    if not isinstance(klass, type) or inspect.isabstract(klass) or getattr(klass, "_is_protocol", False):
        return None
    if _construct_depth >= _MAX_CONSTRUCT_DEPTH:
        return None
    try:
        # A class without its own __init__ has object's (self, /, *args, **kwargs): it's built without arguments
        init_signature = resolved_signature(klass.__init__)  # type: ignore[misc]
    except (TypeError, ValueError, NameError):
        return None
    params = [
        param
        for name, param in list(init_signature.parameters.items())[1:]  # skip self
        if param.kind not in (Parameter.VAR_POSITIONAL, Parameter.VAR_KEYWORD) and not name.startswith("_")
    ]
    return None if any(param.annotation is Parameter.empty for param in params) else params


def _random_constructed(klass: type, candidates: Sequence[tuple[type, list[Parameter]]]) -> Iterator[Any]:
    errors: list[str] = []
    while len(errors) < _MAX_CONSTRUCT_ATTEMPTS:
        match _try_construct(*random.choice(candidates)):
            case Ok(value):
                errors.clear()
                yield value
            case Error(error):
                errors.append(error)
    most_common = Counter(errors).most_common(1)[0][0]  # a tie goes to the first error, not to the set order
    what = "its constructor keeps" if [c for c, _ in candidates] == [klass] else "its subclasses keep"
    raise ValueError(f"No generator found for {klass}: {what} raising ({most_common})")


def _try_construct(klass: type, params: Sequence[Parameter]) -> Result[Any, str]:
    try:
        return Ok(_construct(klass, params))
    except Exception as e:  # noqa: BLE001  any constructor error just rejects this candidate
        return Error(f"{type(e).__name__}: {e}")


def _construct(klass: type, params: Sequence[Parameter]) -> Any:
    global _construct_depth
    # Optional parameters are left out half the time, so the defaults are used too
    chosen = [param for param in params if param.default is Parameter.empty or random.random() < 0.5]
    _construct_depth += 1
    try:
        values = {param.name: first(generate_true(param_predicate(param))) for param in chosen}
    finally:
        _construct_depth -= 1
    args = [values[param.name] for param in chosen if param.kind == Parameter.POSITIONAL_ONLY]
    kwargs = {param.name: values[param.name] for param in chosen if param.kind != Parameter.POSITIONAL_ONLY}
    return klass(*args, **kwargs)


def _random_predicates_of_type(klass: type[Predicate[Any]], kwargs: Mapping[str, Any]) -> Iterator[Predicate[Any]]:
    if klass is Predicate:
        return random_predicates(**kwargs)
    if klass not in predicate_type_registry():
        # No dedicated generator, e.g. ListOfPredicate: build it from its annotated __init__
        return _constructed_instances(klass)
    # A concrete predicate class with a dedicated generator, e.g. InPredicate
    generator_kwargs: dict[str, Any] = {"max_depth": 10, "klass": int, **accepted_kwargs(random_predicates, kwargs)}
    return generate_predicate(klass, **generator_kwargs)


def _is_protocol_class(klass: Any) -> bool:
    return _is_subclass(klass, Protocol) and klass is not Protocol


def _is_comparison_protocol(klass: Any) -> bool:
    """Return whether the protocol requires only ordering methods."""
    if not getattr(klass, "_is_protocol", False):
        return False
    members = protocol_members(klass)
    return bool(members) and members <= protocol_members(SupportsComparison)


def generate_instances_of(annotation: Any, kwargs: Mapping[str, Any]) -> Iterator[Any]:
    # Generic aliases such as Predicate[int], typing.Callable and Iterable[int] map to their origin class
    klass = get_origin(annotation) or annotation

    type_registry = get_type_registry()

    if klass in (Iterator, Generator):
        yield from _random_wrapped(annotation, _generator_over)
        return

    if (builtin := _abc_builtins.get(klass)) and (args := get_args(annotation)):
        # Sequence[int] -> list[int] etc., so the generated items have the requested types
        yield from _generate(GenericAlias(builtin, args))
        return

    if (family_values := _family_generator(klass, annotation)) is not None:
        yield from family_values
        return

    if generator := type_registry.get(klass):
        yield from generator(**accepted_kwargs(generator, kwargs))
        return

    if klass is type:
        # For type[X] yield X and its subclasses, for plain type any class
        # Same rules as the check: TypeVar -> its bound, None -> NoneType, NamedTuple -> namedtuple classes, ...
        yield from generate_true(type_arg_predicate(first(get_args(annotation), object)))
        return

    if klass is ConstrainedT or _is_comparison_protocol(klass):
        # Use the same ordering for both sides of a union like SupportsLT | SupportsGT (#469).
        iterables = [random_ints()]
        yield from random_first_from_iterables(*iterables)
        return

    if _is_subclass(klass, Predicate):
        yield from _random_predicates_of_type(klass, kwargs)
        return

    yield from _constructed_instances(klass, get_args(annotation))
