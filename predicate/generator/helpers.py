import ast
import asyncio
import atexit
import cmath
import io
import ipaddress
import keyword
import logging
import math
import random
import re
import string
import sys
import tempfile
import types
from collections import Counter, namedtuple
from collections.abc import Callable, Collection, Hashable, Iterable, Iterator, Mapping, Sequence, Sized
from collections.abc import Set as AbstractSet
from datetime import date, datetime, time, timedelta, timezone, tzinfo
from decimal import Decimal
from enum import Enum, Flag
from fractions import Fraction
from functools import cache, reduce, wraps
from inspect import Parameter, Signature, signature
from itertools import chain, count, cycle, islice
from operator import or_
from pathlib import Path, PurePath
from random import choices
from time import gmtime, struct_time
from typing import Annotated, Any, Final, ForwardRef, Literal, Protocol, TypeVar, get_args, runtime_checkable
from uuid import UUID, uuid4

from more_itertools import first, interleave, random_permutation, repeatfunc, roundrobin, take, unique_everseen

from predicate.and_predicate import AndPredicate
from predicate.eq_predicate import EqPredicate, eq_p
from predicate.function_predicate import fn_p
from predicate.generator.generate_predicate import PredicateKlass, generate_predicate, typed_predicate_type_registry
from predicate.is_instance_predicate import is_int_p, is_str_p
from predicate.is_named_tuple_predicate import is_named_tuple_class
from predicate.ne_predicate import NePredicate
from predicate.not_in_predicate import not_in_p
from predicate.not_predicate import NotPredicate
from predicate.or_predicate import OrPredicate
from predicate.predicate import Predicate, SupportsComparison
from predicate.range_predicate import ge_le_p
from predicate.regex_predicate import regex_p
from predicate.xor_predicate import XorPredicate


def random_first_from_iterables(*iterables: Iterable[Any]) -> Iterator[Any]:
    remaining = [it for it in iterables if it]

    # An iterable that runs out is dropped, instead of being picked (and failing) forever
    while remaining:
        chosen_iterable = random.choice(remaining)
        try:
            yield next(iter(chosen_iterable))
        except StopIteration:
            remaining = [it for it in remaining if it is not chosen_iterable]


def set_from_list[T](value: Sequence[T]) -> Iterator[set[T]]:
    try:
        result = set(value)
    except TypeError:  # unhashable elements
        return
    if len(result) == len(value):
        yield set(random_permutation(result))


def random_complex_numbers(radius: float = 1e6) -> Iterator[complex]:
    valid_amplitudes = random_floats(lower=0.0, upper=radius)
    valid_angles = random_floats(lower=0.0, upper=2 * math.pi)

    yield from (cmath.rect(amplitude, angle) for amplitude, angle in zip(valid_amplitudes, valid_angles, strict=False))


def random_callables() -> Iterator[Callable[..., Any]]:
    yield from random_first_from_iterables(random_lambdas(), random_functions(), random_callable_objects())


def generate_lambda(arg_names: Sequence[str]) -> types.FunctionType:
    # Start from a compiled "return 0" so the bytecode is always valid for the running Python version
    code = (lambda: 0).__code__.replace(
        co_argcount=len(arg_names),
        co_nlocals=len(arg_names),
        co_varnames=tuple(arg_names),
        co_filename="<generated>",
    )
    return types.FunctionType(code, {})


default_nr_of_parameters_p: Final = eq_p(1)

# A keyword (e.g. `as`) is not allowed as a parameter, field or lambda argument name
_name_p: Final = not_in_p(keyword.kwlist)


def random_lambdas(nr_of_parameters_p: Predicate[Any] = default_nr_of_parameters_p) -> Iterator[types.FunctionType]:
    value_p = regex_p("[a-z]{2,3}") & _name_p
    valid_parameter_lists = random_lists(length_p=nr_of_parameters_p, value_p=value_p)
    yield from (generate_lambda(list(arg_names)) for arg_names in valid_parameter_lists)


default_size_p: Final = ge_le_p(lower=0, upper=5)


def random_signatures(nr_of_parameters_p: Predicate[int] = default_size_p) -> Iterator[Signature]:
    value_p = regex_p("[a-z]{2,3}") & _name_p
    valid_parameter_lists = random_lists(length_p=nr_of_parameters_p, value_p=value_p)

    def to_signature(names: Sequence[str]) -> Signature:
        return Signature([Parameter(name, Parameter.POSITIONAL_OR_KEYWORD) for name in unique_everseen(names)])

    yield from (to_signature(names) for names in valid_parameter_lists)


def random_type_vars() -> Iterator[TypeVar]:
    """Yield free, bound and constrained type variables."""
    names = (random.choices(string.ascii_uppercase, k=random.randint(1, 3)) for _ in count())
    makers: list[Callable[[str], TypeVar]] = [
        TypeVar,
        lambda name: TypeVar(name, bound=int),
        lambda name: TypeVar(name, int, str),
    ]
    yield from (random.choice(makers)("".join(name)) for name in names)


def random_parameters() -> Iterator[Parameter]:
    kinds = [
        Parameter.POSITIONAL_ONLY,
        Parameter.POSITIONAL_OR_KEYWORD,
        Parameter.VAR_POSITIONAL,
        Parameter.KEYWORD_ONLY,
        Parameter.VAR_KEYWORD,
    ]
    annotations = [Parameter.empty, int, str, Any]
    while True:
        yield Parameter(
            random.choice(["a", "b", "x", "value", "items"]),
            random.choice(kinds),
            annotation=random.choice(annotations),
        )


def random_functions(nr_of_parameters_p: Predicate[int] = default_size_p) -> Iterator[Callable[..., Any]]:
    yield from (function_with_signature(sig) for sig in random_signatures(nr_of_parameters_p))


def random_callable_objects(nr_of_parameters_p: Predicate[int] = default_size_p) -> Iterator[Callable[..., Any]]:
    yield from (callable_object_with_signature(sig) for sig in random_signatures(nr_of_parameters_p))


class NoValuesFoundError(ValueError):
    """No value was found that satisfies the predicate, e.g. for a predicate that is never true."""


def values_or_nothing[T](values: Iterator[T]) -> Iterator[T]:
    """Return the values, or no values at all when the predicate they are generated for has none."""
    try:
        yield from values
    except NoValuesFoundError:
        return


def random_lengths(length_p: Predicate[int]) -> Iterator[int]:
    """Return collection lengths: 0 (the empty collection) at most once and first, then only positive lengths (#356).

    The empty collection is a valuable edge case, but exercise with a small n only sees the start of the stream.
    """
    from predicate import generate_true

    if length_p(0):
        yield 0
    lengths = values_or_nothing(generate_true(length_p))
    # ponytail: a length_p without a positive length in 100 draws (e.g. eq_p(0)) is taken to allow only 0
    # length_p may accept non-ints (e.g. Predicate[Any]) or negative ones (e.g. ~ge_p(0)): without a usable length in
    # 100 draws there is none, and the stream is not searched further, as it may never give one
    head = [n for n in take(100, lengths) if _is_length(n)]
    if not head:
        return
    positive = any(n > 0 for n in head)
    # Bounded: when only 0 is allowed, a random length is rarely 0, and the search for the next one must end
    yield from satisfying(
        chain(head, lengths), lambda n: _is_length(n) and (n > 0 if positive else n >= 0), FILTER_ATTEMPTS
    )


def _is_length(n: object) -> bool:
    return isinstance(n, int) and not isinstance(n, bool) and n >= 0


_KEY_ATTEMPTS: Final = 100


def random_dicts(
    *,
    key_p: Predicate[Any] = is_str_p,
    value_p: Predicate[Any] = is_int_p,
    size_p: Predicate[int] = default_size_p,
) -> Iterator[dict[Any, Any]]:
    from predicate import generate_true

    valid_keys = generate_true(key_p)
    valid_values = generate_true(value_p)
    valid_sizes = random_lengths(size_p)

    # A bounded draw per dict: when the keys have few distinct values (e.g. only 3), the dict is smaller, not endless
    keys = (take(s, unique_everseen(islice(valid_keys, _KEY_ATTEMPTS))) for s in valid_sizes)
    yield from (dict(zip(key_list, valid_values, strict=False)) for key_list in keys)


def random_counters() -> Iterator[Counter[Any]]:
    yield from (Counter(d) for d in random_dicts())


if sys.version_info >= (3, 15):

    def random_frozendicts(
        *,
        key_p: Predicate[Any] = is_str_p,
        value_p: Predicate[Any] = is_int_p,
        size_p: Predicate[int] = default_size_p,
    ) -> Iterator[frozendict[Any, Any]]:  # noqa: F821
        yield from (
            frozendict(random_dict)  # noqa: F821
            for random_dict in random_dicts(key_p=key_p, value_p=value_p, size_p=size_p)
        )

    def random_sentinels() -> Iterator[sentinel]:  # noqa: F821
        yield from (sentinel(name) for name in random_strings(length_p=non_empty_length_p))  # noqa: F821


if sys.version_info >= (3, 14):
    from string.templatelib import Template

    def random_templates() -> Iterator[Template]:
        yield from (Template(s) for s in random_strings())


def random_datetimes(lower: datetime | None = None, upper: datetime | None = None) -> Iterator[datetime]:
    start = lower or datetime(year=1980, month=1, day=1)
    end = upper or datetime(year=2050, month=1, day=1)
    if start > end:
        return  # an empty range, e.g. ge_lt_p(d, d): no value fits

    now = datetime.now()

    if start <= now <= end:
        yield now

    while True:
        delta = end - start
        int_delta = (delta.days * 24 * 60 * 60) + delta.seconds
        random_second = random.randint(0, int_delta)  # inclusive, so ge_le_p(d, d) yields d
        yield start + timedelta(seconds=random_second)


# The predicates that accept a value of any type: unlike gt_p(0) they don't raise a TypeError on a str
_any_value_predicate_types: Final = (EqPredicate, NePredicate, AndPredicate, OrPredicate, XorPredicate, NotPredicate)


def random_predicates(*, max_depth: int = 10, klass: PredicateKlass = int) -> Iterator[Predicate[Any]]:
    """Return predicates over values of klass; for Any only the ones that can be applied to a value of any type."""
    subclasses = [
        subclass
        for subclass in Predicate.__subclasses__()
        if subclass in typed_predicate_type_registry() and (klass is not Any or subclass in _any_value_predicate_types)
    ]

    iterables = [generate_predicate(subclass, max_depth=max_depth, klass=klass) for subclass in subclasses]

    yield from random_first_from_iterables(*iterables)


def random_predicates_like(predicate: Predicate[Any], *, max_depth: int = 3) -> Iterator[Predicate[Any]]:
    """Return random predicates over the values the predicate applies to; int if that class is unknown or unsupported."""
    try:
        klass = predicate.klass
    except NotImplementedError:
        klass = int
    klass = klass[0] if isinstance(klass, tuple) and len(klass) == 1 else klass
    return random_predicates(max_depth=max_depth, klass=klass if klass in get_args(PredicateKlass.__value__) else int)


default_length_p: Final = ge_le_p(lower=0, upper=10)
non_empty_length_p: Final = ge_le_p(lower=1, upper=10)


def random_sets(length_p: Predicate[int] = default_length_p, value_p: Predicate[Any] = is_int_p) -> Iterator[set[Any]]:
    from predicate import generate_true

    # ponytail: stops when value_p can't give that many distinct values (e.g. 3 bools), so it can't hang
    candidates = ((length, set(take(length, generate_true(value_p)))) for length in random_lengths(length_p))
    yield from (result for _, result in satisfying(candidates, lambda c: len(c[1]) == c[0], FILTER_ATTEMPTS))


def _random_subset[T](v: AbstractSet[T]) -> set[T]:
    chance = random.random()
    return {element for element in v if random.random() < chance}


def random_sets_around[T](v: AbstractSet[T]) -> Iterator[set[T | int]]:
    """Random sets built from a subset of v and elements outside v, so they overlap v in every possible way."""
    subsets = chain((set(), set(v)), repeatfunc(_random_subset, None, v))
    yield from (subset | (extra - v) for subset, extra in zip(subsets, random_sets(), strict=False))


_MAX_SEED_SIZE: Final = 1000
_SEED_ATTEMPTS: Final = 100


def _as_sets(value: object) -> list[set[Any]]:
    # Only finite, reasonably small collections: set() on an iterator or range(10**12) would never return
    if not isinstance(value, Collection) or len(value) > _MAX_SEED_SIZE:
        return []
    try:
        return [set(value)]
    except TypeError:  # unhashable elements
        return []


def set_operation_candidates[T](v: AbstractSet[T], results: Iterator[object]) -> Iterator[set[T | int]]:
    """Candidate inputs for a set operation with v, given values (results) wanted from that operation.

    For each wanted result r, one of r, r | v, r - v and r ^ v is an input that gives r back for union,
    intersection, difference and symmetric difference. Random sets around v are mixed in.
    """
    # Stops after _SEED_ATTEMPTS results in a row that are no usable collection, so a predicate that only accepts
    # e.g. None or floats can't make roundrobin wait forever for a seed
    converted = satisfying((_as_sets(r) for r in results), bool, _SEED_ATTEMPTS)
    seeds = (set(c) for [s] in converted for c in (s, s | v, s - v, s ^ v))
    yield from roundrobin(random_sets_around(v), seeds)


def random_equal_sets[T](v: AbstractSet[T]) -> Iterator[Collection[T]]:
    """Generate collections that equal v as a set: set, frozenset, list or tuple, shuffled and with duplicates."""
    elements = list(v)

    def collection() -> Collection[T]:
        duplicates = random.choices(elements, k=random.randint(0, 2)) if elements else []
        return random.choice((set, frozenset, list, tuple))([*random_permutation(elements), *duplicates])

    yield set(v)
    yield from repeatfunc(collection)


def random_counters_around[T](v: Counter[T]) -> Iterator[Counter[T | int]]:
    """Random counters close to v: counts up to those of v, sometimes more, and sometimes an extra element."""

    def counter() -> Counter[T | int]:
        slack = random.choice((0, 0, 1))
        counts = Counter({element: random.randint(0, max(n, 0) + slack) for element, n in v.items()})
        return counts + Counter({random.choice(range(-5, 5)): 1} if slack else {})

    yield from repeatfunc(counter)


def random_partitions[T](v: AbstractSet[T]) -> Iterator[list[frozenset[T]]]:
    """Random partitions of v: non-empty, disjoint blocks whose union is v."""

    def partition() -> list[frozenset[T]]:
        blocks: list[set[T]] = [set() for _ in range(random.randint(1, max(len(v), 1)))]
        for element in v:
            random.choice(blocks).add(element)
        return [frozenset(block) for block in blocks if block]

    yield from repeatfunc(partition)


def random_non_partitions[T](v: AbstractSet[T]) -> Iterator[list[frozenset[T | int]]]:
    """Generate near-partitions of v: with an empty block, a repeated block, a missing element or an extra element."""
    foreign = first(element for element in count() if element not in v)

    def spoil(partition: Sequence[frozenset[T | int]]) -> list[frozenset[T | int]]:
        spoiled = [[*partition, frozenset()], [*partition, frozenset({foreign})]]
        spoiled += [[*partition, partition[0]], [*partition[1:]]] if partition else []
        return random.choice(spoiled)

    yield from (spoil(partition) for partition in random_partitions(v))


def random_frozensets(
    length_p: Predicate[int] = default_length_p, value_p: Predicate[Any] = is_int_p
) -> Iterator[frozenset[Any]]:
    yield from (frozenset(random_set) for random_set in random_sets(length_p=length_p, value_p=value_p))


def random_bools() -> Iterator[bool]:
    yield from (False, True)
    yield from repeatfunc(random.choice, None, (False, True))


def random_containers() -> Iterator[list[Any] | dict[Any, Any]]:
    yield from cycle(([], {}))


def random_hashables() -> Iterator[Hashable]:
    yield from interleave(
        random_bools(), random_ints(), random_strings(), random_floats(), random_datetimes(), random_uuids()
    )


def random_non_hashables() -> Iterator[Collection[Any]]:
    yield from interleave(random_lists(), random_dicts())


def random_strings(length_p: Predicate[int] = default_length_p) -> Iterator[str]:
    population = string.ascii_letters + string.digits
    yield from ("".join(choices(population, k=length)) for length in random_lengths(length_p))


_CHARS = sorted(string.ascii_letters + string.digits)


def _random_tail() -> str:
    return "".join(choices(_CHARS, k=random.randint(0, 3)))


def random_strings_greater(v: str) -> Iterator[str]:
    """Return strings greater than v. They are built from v, not searched for, so this also works near the top."""
    while True:
        k = random.randint(0, len(v))  # keep v[:k], then continue with a character that makes the string greater
        higher = [c for c in _CHARS if k == len(v) or c > v[k]]
        yield from [v[:k] + random.choice(higher) + _random_tail()] if higher else []


def random_strings_lower(v: str) -> Iterator[str]:
    """Return strings lower than v. They are built from v, not searched for; there are none for the empty string."""
    while v:
        k = random.randint(0, len(v) - 1)
        lower = [c for c in _CHARS if c < v[k]]
        # A proper prefix of v is always lower than v, so is v[:k] followed by a lower character
        yield v[:k] + (random.choice(lower) + _random_tail() if lower and random.random() < 0.5 else "")


def random_floats(lower: float = -1e6, upper: float = 1e6) -> Iterator[float]:
    if lower > upper:
        return  # an empty range, e.g. ge_lt_p(0.0, 0.0): no value fits, and the loop below would never yield

    anchor = min(max(0.0, lower), upper)  # the point of the range closest to 0, so the windows can't miss the range

    def between(limit: float) -> Iterator[float]:
        low = max(anchor - limit, lower)
        high = min(anchor + limit, upper)
        if high >= low:
            yield from (random.uniform(low, high) for _ in range(int(limit)))

    while True:
        yield from between(1.0)
        yield from between(10.0)
        yield from between(100.0)


def random_ints(lower: int = -sys.maxsize, upper: int = sys.maxsize, **_kwargs: Any) -> Iterator[int]:
    if lower > upper:
        return  # an empty range, e.g. ge_lt_p(0, 0): no value fits, and the loop below would never yield

    anchor = min(max(0, lower), upper)  # the point of the range closest to 0, so the windows can't miss the range

    def between(limit: int) -> Iterator[int]:
        low = max(anchor - limit, lower)
        high = min(anchor + limit, upper)
        if high >= low:
            yield from (random.randint(low, high) for _ in range(limit))

    if lower <= 0 <= upper:
        yield 0

    while True:
        yield from between(1)
        yield from between(10)
        yield from between(100)


def random_iterables(
    length_p: Predicate[int] = default_length_p, value_p: Predicate[Any] = is_int_p
) -> Iterator[Iterable[Any]]:
    # A list or a tuple of each length, so the empty one comes once instead of once per kind; an empty one can be any
    # empty iterable, so e.g. is_dict_p & is_empty_p and is_str_p & is_empty_p still find values
    kinds = (list, tuple)
    empty_kinds = (list, tuple, dict, str)
    yield from (
        random.choice(kinds)(values) if values else random.choice(empty_kinds)()
        for values in random_lists(length_p=length_p, value_p=value_p)
    )


def random_lists(
    length_p: Predicate[int] = default_length_p, value_p: Predicate[Any] = is_int_p
) -> Iterator[list[Any]]:
    from predicate import generate_true

    yield from (take(n, generate_true(value_p)) for n in random_lengths(length_p))


def random_tuples(
    length_p: Predicate[int] = default_length_p, value_p: Predicate[Any] = is_int_p
) -> Iterator[tuple[Any, ...]]:
    yield from (tuple(random_list) for random_list in random_lists(length_p=length_p, value_p=value_p))


def random_frames() -> Iterator[types.FrameType]:
    """Return live frames of different depths: a frame can't be constructed, only captured from running code."""

    def capture(depth: int) -> types.FrameType:
        return capture(depth - 1) if depth else sys._getframe()  # noqa: SLF001

    yield from (capture(depth) for depth in random_ints(lower=0, upper=5))


def random_modules() -> Iterator[types.ModuleType]:
    """Yield a fresh, unregistered module with a generated function for each input."""
    # A name in sys.modules is skipped: instrument_module looks up the function's module by name
    names = (name for index in count() if (name := f"generated_{index}") not in sys.modules)
    for name, func in zip(names, random_functions(), strict=False):
        module = types.ModuleType(name)
        func.__module__ = name
        module.__dict__[func.__name__] = func
        yield module


def random_uuids() -> Iterator[UUID]:
    yield from repeatfunc(uuid4)


_MAX_UUID: Final = 2**128 - 1


def random_uuids_between(lower: int = 0, upper: int = _MAX_UUID) -> Iterator[UUID]:
    """Return uuids whose int lies in lower..upper (both inclusive), the order of uuids; none if the range is empty."""
    lower, upper = max(lower, 0), min(upper, _MAX_UUID)  # a UUID's int is 0..2**128 - 1
    if lower <= upper:
        yield from repeatfunc(lambda: UUID(int=random.randint(lower, upper)))


def random_anys() -> Iterator[Any]:
    yield from interleave(random_bools(), random_ints(), random_strings(), random_floats(), random_datetimes())


def random_named_tuples() -> Iterator[tuple[Any, ...]]:
    # ponytail: every value gets a fresh namedtuple class; cache classes if that turns out to be slow
    field_names = random_lists(length_p=ge_le_p(lower=0, upper=4), value_p=regex_p("[a-z]{2,4}") & _name_p)
    for names in field_names:
        klass = namedtuple("RandomNamedTuple", unique_everseen(names))  # type: ignore[misc]  # noqa: PYI024
        yield klass(*take(len(klass._fields), random_anys()))


_named_tuple_class_p: Final = fn_p(
    is_named_tuple_class,
    generate_true_fn=lambda: random_named_tuple_classes(),  # noqa: PLW0108  defined further down
    generate_false_fn=random_ints,
)


def random_named_tuple_instances(klass: Annotated[type, _named_tuple_class_p]) -> Iterator[tuple[Any, ...]]:
    from predicate import generate_true
    from predicate.spec.annotation import annotation_to_predicate
    from predicate.spec.hints import class_hints

    # Fields without an annotation (collections.namedtuple) accept any value
    hints = class_hints(klass)
    generators = [generate_true(annotation_to_predicate(hints.get(field, Any))) for field in klass._fields]  # type: ignore[attr-defined]
    while True:
        yield klass(*(next(generator) for generator in generators))


# The classes random_values_of_type can build values of; a Literal so exercise passes exactly these (like PredicateKlass)
type ValueKlass = Literal[bool, datetime, float, int, str, UUID, Any, object]  # type: ignore[valid-type]


def random_values_of_type(klass: ValueKlass) -> Iterator[Any]:
    type_registry: dict[type, Callable[[], Iterator[Any]]] = {
        bool: random_bools,
        datetime: random_datetimes,
        int: random_ints,
        float: random_floats,
        str: random_strings,
        UUID: random_uuids,
    }

    if generator := type_registry.get(klass):
        yield from generator()
    elif klass in (Any, object):  # every value is an object
        yield from random_anys()
    else:
        raise ValueError(f"No generator found for {klass}")


def random_constrained_values_of_type[T: SupportsComparison](klass: type[T]) -> Iterator[T]:
    type_registry: dict[type, Callable[[], Iterator[Any]]] = {
        int: random_ints,
        float: random_floats,
        str: random_strings,
    }

    if generator := type_registry.get(klass):
        yield from generator()
    else:
        yield from []
        # raise ValueError(f"No generator found for {klass}")


def random_constrained_pairs_of_type[T: SupportsComparison](klass: type[T]) -> Iterator[tuple[T, T]]:
    def ordered_tuple(x: T, y: T) -> tuple[T, T]:
        return (x, y) if x <= y else (y, x)

    values_1 = random_constrained_values_of_type(klass)
    values_2 = random_constrained_values_of_type(klass)
    values = zip(values_1, values_2, strict=False)

    yield from (ordered_tuple(x, y) for x, y in values)


_MISSING = object()


def sample_optional_fields(generators: Mapping[str, Iterator[Any]]) -> dict[str, Any]:
    """Return values for a random subset of the optional fields, one generator per field."""
    optional_keys = random.sample(list(generators), k=random.randint(0, len(generators)))
    values = {key: next(generators[key], _MISSING) for key in optional_keys}
    return {key: value for key, value in values.items() if value is not _MISSING}


def satisfying[T](values: Iterator[T], predicate: Callable[[T], bool], attempts: int) -> Iterator[T]:
    """Return the values that satisfy the predicate; stops after attempts misses in a row, so it can't hang.

    E.g. is_tuple_p & is_empty_p: random tuples are only rarely empty.
    """
    misses = 0
    for value in values:
        if predicate(value):
            misses = 0
            yield value
        else:
            misses += 1
            if misses == attempts:
                return


# Random ints, uuids and anys are cheap to draw, so a predicate gets many chances before it is given up on
FILTER_ATTEMPTS: Final = 1000


def generate_datetimes(predicate: Predicate[datetime]) -> Iterator[datetime]:
    yield from satisfying(random_datetimes(), predicate, FILTER_ATTEMPTS)


def generate_floats(predicate: Predicate[float]) -> Iterator[float]:
    yield from satisfying(random_floats(), predicate, FILTER_ATTEMPTS)


def generate_strings(predicate: Predicate[str]) -> Iterator[str]:
    yield from satisfying(random_strings(), predicate, FILTER_ATTEMPTS)


def generate_ints(predicate: Predicate[int]) -> Iterator[int]:
    yield from satisfying(random_ints(), predicate, FILTER_ATTEMPTS)


def generate_anys(predicate: Predicate[Any]) -> Iterator[Any]:
    yield from satisfying(random_anys(), predicate, FILTER_ATTEMPTS)


def evaluate_comp(predicate: Predicate[Any], x: Any) -> bool | None:
    """Evaluate predicate on x, returning None if it raises (random input the function can't handle)."""
    try:
        return predicate(x)
    except Exception:  # noqa: BLE001
        return None


def generate_even_numbers() -> Iterator[int]:
    yield from (value * 2 for value in random_ints())


def generate_odd_numbers() -> Iterator[int]:
    yield from (value + 1 for value in generate_even_numbers())


def function_with_signature(sig: Signature) -> Callable[..., Any]:
    # inspect.signature reads __signature__, so the function only needs to carry it
    def function(*args: Any, **kwargs: Any) -> None:
        return None

    function.__signature__ = sig  # type: ignore[attr-defined]
    return function


class CallableObject:
    """Instance whose class implements __call__, so it is a Callable without being a function."""

    # Callables usually have a name; code that reports on them (e.g. instrument) reads it
    __name__ = "callable_object"

    def __call__(self, *args: Any, **kwargs: Any) -> None:
        return None


def callable_object_with_signature(sig: Signature) -> Callable[..., Any]:
    # inspect.signature reads __signature__ from the instance before it looks at type(obj).__call__
    obj = CallableObject()
    obj.__signature__ = sig  # type: ignore[attr-defined]
    return obj


def with_parameters(sig: Signature, *parameters: Parameter) -> Signature:
    """Add the parameters to the signature, leaving out the ones that don't fit, e.g. a name that is already in use."""
    return reduce(_with_parameter, parameters, sig)


def _with_parameter(sig: Signature, parameter: Parameter) -> Signature:
    # A stable sort on kind keeps the order of the original parameters, so the result is a valid signature
    try:
        return sig.replace(parameters=sorted([*sig.parameters.values(), parameter], key=lambda p: p.kind))
    except ValueError:  # duplicate name, or a parameter without a default after one with a default
        return sig


def unused_name(sig: Signature) -> str:
    return next(name for name in (f"extra{i}" for i in count()) if name not in sig.parameters)


@cache
def _accepted_names(f: Callable[..., Any]) -> frozenset[str] | None:
    params = signature(f).parameters.values()
    if any(p.kind == Parameter.VAR_KEYWORD for p in params):
        return None  # accepts everything
    return frozenset(p.name for p in params)


def accepted_kwargs(f: Callable[..., Any], kwargs: Mapping[str, Any]) -> Mapping[str, Any]:
    """Keep only the keyword arguments f accepts, e.g. drop length_p for a generator that has no length."""
    if not kwargs or (names := _accepted_names(f)) is None:
        return kwargs
    return {key: value for key, value in kwargs.items() if key in names}


@runtime_checkable
class SingleDispatch(Protocol):
    """What functools.singledispatch returns, which has no class to refer to at runtime."""

    registry: Any

    def dispatch(self, cls: Any) -> Callable[..., Any]: ...

    def register(self, cls: Any, func: Any = None) -> Callable[..., Any]: ...

    def __call__(self, *args: Any, **kwargs: Any) -> Any: ...


def ignore_unknown_kwargs(dispatcher: SingleDispatch) -> SingleDispatch:
    """Drop keyword arguments the dispatched generator doesn't accept."""

    @wraps(dispatcher)
    def wrapper(predicate: Predicate[Any], /, **kwargs: Any) -> Any:
        f = dispatcher.dispatch(type(predicate))
        return f(predicate, **accepted_kwargs(f, kwargs))

    wrapper.register = dispatcher.register  # type: ignore[attr-defined]
    wrapper.dispatch = dispatcher.dispatch  # type: ignore[attr-defined]
    wrapper.registry = dispatcher.registry  # type: ignore[attr-defined]
    return wrapper  # type: ignore[return-value]


def random_enum_members(klass: type[Enum]) -> Iterator[Enum]:
    members = list(klass)
    if not members:
        return
    if issubclass(klass, Flag):
        # Flags are meant to be combined, so also yield random combinations, including the empty flag
        yield from repeatfunc(lambda: reduce(or_, random.sample(members, random.randint(0, len(members))), klass(0)))
    else:
        yield from repeatfunc(random.choice, None, members)


def random_bytes(length_p: Predicate[int] = default_length_p) -> Iterator[bytes]:
    yield from map(random.randbytes, random_lengths(length_p))


def random_bytearrays() -> Iterator[bytearray]:
    yield from map(bytearray, random_bytes())


def random_dates() -> Iterator[date]:
    yield from (value.date() for value in random_datetimes())


def random_times() -> Iterator[time]:
    yield from (value.time() for value in random_datetimes())


def random_timedeltas() -> Iterator[timedelta]:
    yield timedelta(0)
    # ponytail: seconds range of about ±100 years, add day/microsecond extremes if functions need them
    yield from repeatfunc(lambda: timedelta(seconds=random.uniform(-3e9, 3e9)))


@cache
def _scratch_directory() -> tempfile.TemporaryDirectory[str]:
    # Kept alive by the cache: it is removed when the interpreter exits
    return tempfile.TemporaryDirectory(prefix="predicate-exercise-")


def random_paths(klass: type[PurePath] = Path) -> Iterator[PurePath]:
    """Generate paths of alphanumeric segments, so never ".." and no segment is absolute.

    A concrete Path is where a function acts on the real filesystem (delete, write, move): it is generated inside a
    temporary directory, with at least one segment so it is never the directory itself or ".", never relative to the
    working directory (#323). A PurePath never touches the filesystem, so it stays relative and may be empty.
    """
    root = (Path(_scratch_directory().name),) if issubclass(klass, Path) else ()
    segments = random_strings(length_p=ge_le_p(lower=1, upper=8))
    while True:
        yield klass(*root, *take(random.randint(len(root), 4), segments))


def random_decimals() -> Iterator[Decimal]:
    yield from (Decimal(0), Decimal("-1.5"), Decimal("0.000001"))
    # NaN and Infinity are left out: they break most arithmetic code
    yield from interleave(map(Decimal, random_ints()), map(Decimal, map(str, random_floats())))


def random_supports(protocol: type) -> Iterator[Any]:
    """Generate values for a typing.Supports* protocol, keeping the candidates that implement it."""
    candidates = interleave(random_ints(), random_floats(), random_complex_numbers(), random_decimals(), random_bytes())
    yield from satisfying(candidates, lambda value: isinstance(value, protocol), FILTER_ATTEMPTS)


def random_sized() -> Iterator[Sized]:
    yield from interleave(random_strings(), random_lists(), random_dicts(), random_sets(), random_tuples())


_simple_patterns: Final = (r"", r"a", r"\d+", r"[a-z]*", r"^\w+$", r"(ab|cd)?", r".", r"x{2,3}")


def random_patterns(kind: type = str) -> Iterator[re.Pattern[Any]]:
    patterns = [pattern if kind is str else pattern.encode() for pattern in _simple_patterns]
    yield from repeatfunc(lambda: re.compile(random.choice(patterns)))


def random_slices() -> Iterator[slice]:
    small = list(range(-5, 6))
    steps = [None, *(n for n in small if n)]  # step 0 raises ValueError on use
    while True:
        yield slice(random.choice([None, *small]), random.choice([None, *small]), random.choice(steps))


def random_ranges() -> Iterator[range]:
    while True:
        yield range(random.randint(-10, 10), random.randint(-10, 10), random.choice([1, 2, 3, -1, -2]))


def random_struct_times() -> Iterator[struct_time]:
    # 1970..2100, so time.mktime and strftime accept them on every platform
    while True:
        yield gmtime(random.randint(0, 4_102_444_800))


def random_tzinfos() -> Iterator[tzinfo]:
    yield timezone.utc
    while True:
        yield timezone(timedelta(minutes=random.randint(-23 * 60, 23 * 60)))


def random_exceptions() -> Iterator[Exception]:
    kinds = [ValueError, TypeError, KeyError, RuntimeError, OSError, Exception]
    yield from (random.choice(kinds)(message) for message in random_strings())


def random_forward_refs() -> Iterator[ForwardRef]:
    names = ["int", "str", "float", "bool", "bytes", "list[int]", "dict[str, int]", "int | None"]
    while True:
        yield ForwardRef(random.choice(names))


def random_code_objects() -> Iterator[types.CodeType]:
    sources = ["0", "x", "x + 1", "[i for i in range(3)]", "'a' * 2", "None"]
    while True:
        yield compile(random.choice(sources), "<generated>", "eval")


def random_text_ios() -> Iterator[io.StringIO]:
    yield from map(io.StringIO, random_strings())


def random_ios() -> Iterator[io.IOBase]:
    yield from interleave(map(io.BytesIO, random_bytes()), random_text_ios())


def random_named_tuple_classes() -> Iterator[type]:
    field_names = random_lists(length_p=ge_le_p(lower=0, upper=4), value_p=regex_p("[a-z]{2,4}") & _name_p)
    yield from (namedtuple("RandomNamedTuple", unique_everseen(names)) for names in field_names)  # noqa: PYI024


def random_typed_dict_classes() -> Iterator[type]:
    from typing import TypedDict

    field_names = random_lists(length_p=ge_le_p(lower=0, upper=4), value_p=regex_p("[a-z]{2,4}") & _name_p)
    field_types = [int, str, float, bool, list[int]]
    for names in field_names:
        yield TypedDict("RandomTypedDict", {name: random.choice(field_types) for name in names})  # type: ignore[operator]


# Valid on every supported Python (3.12+); together they contain nearly every concrete ast node class
_AST_SNIPPETS: Final = (
    "import os\nfrom a import b as c\nglobal g\nassert x, 'msg'\ntype T[U, *Ts, **P] = int",
    "def f(a, b=1, /, *args, c: int = 2, **kw) -> int:\n    'doc'\n    x = y = a + b\n    x += 1\n"
    "    z = [i * 2 for i in a if i] + [*a] + list(i for i in a) + list({i for i in a})\n"
    "    return {k: v for k, v in kw.items()}",
    "for i in range(3):\n    if i and not x or i < 2 or i in y or i is None:\n        continue\nwhile False:\n    break",
    "with open(p) as fh:\n    pass\ntry:\n    raise ValueError(x)\nexcept ValueError as e:\n    del e\nfinally:\n    pass",
    "try:\n    pass\nexcept* OSError:\n    pass",
    "async def g():\n    async with x as y:\n        await y\n    async for z in y:\n        yield z\n"
    "def h():\n    def i():\n        nonlocal x\n    yield from x",
    "class C(B, metaclass=M):\n    attr: int = 1\n    @property\n    def p(self):\n        return lambda q: q[1:2]",
    "match x:\n    case [1, *rest]:\n        pass\n    case {'k': v}:\n        pass\n    case P(a=1) | None:\n        pass",
    "f'{x!r:>10}'\n(a := 1)\nb if c else d\n-a + ~b - +c\n{1, 2}\n[1, 2]\n{1: 2}\n"
    "a / b // c % d ** e @ f << g >> h & i | j ^ k\na == b != c < d <= e > f >= g not in h is not i",
)


def random_ast_nodes(klass: type[ast.AST] = ast.AST) -> Iterator[ast.AST]:
    """Yield nodes from parsed snippets that are instances of klass, e.g. ast.FunctionDef or ast.expr."""
    # Template strings (t"...") only parse on 3.14+
    snippets = (*_AST_SNIPPETS, "t'{x}'") if sys.version_info >= (3, 14) else _AST_SNIPPETS
    nodes = [node for snippet in snippets for node in ast.walk(ast.parse(snippet)) if isinstance(node, klass)]
    nodes += [
        node
        for node in (
            ast.parse("x", mode="eval"),
            ast.parse("()->int", mode="func_type"),
            ast.parse("x", mode="single"),
            *ast.parse("x = 1  # type: ignore", type_comments=True).type_ignores,
        )
        if isinstance(node, klass)
    ]
    if not nodes:
        return  # deprecated classes such as ast.Index or ast.Param never appear in a parsed tree
    while True:
        yield random.choice(nodes)


def random_log_records() -> Iterator[logging.LogRecord]:
    levels = [logging.DEBUG, logging.INFO, logging.WARNING, logging.ERROR, logging.CRITICAL]
    names = random_strings(length_p=non_empty_length_p)
    # msg is used as a %-format string by getMessage(), so it must not contain a % without matching args
    messages = (message.replace("%", "%%") for message in random_strings())
    while True:
        level = random.choice(levels)
        yield logging.LogRecord(next(names), level, "<generated>", random.randint(1, 1000), next(messages), (), None)


def random_loggers() -> Iterator[logging.Logger]:
    # ponytail: real loggers registered under a "predicate.generated" prefix; logging keeps them for the process
    yield from (
        logging.getLogger(f"predicate.generated.{name}") for name in random_strings(length_p=non_empty_length_p)
    )


_event_loops: list[asyncio.AbstractEventLoop] = []


def random_event_loops() -> Iterator[asyncio.AbstractEventLoop]:
    # ponytail: a small pool, reused for every value and closed at exit, so generating doesn't leak sockets
    if not _event_loops:
        _event_loops.extend(asyncio.new_event_loop() for _ in range(3))
        atexit.register(lambda: [loop.close() for loop in _event_loops])
    while True:
        yield random.choice(_event_loops)


def random_ipv4_addresses() -> Iterator[ipaddress.IPv4Address]:
    yield from (ipaddress.IPv4Address(0), ipaddress.IPv4Address("127.0.0.1"))
    while True:
        yield ipaddress.IPv4Address(random.getrandbits(32))


def random_ipv6_addresses() -> Iterator[ipaddress.IPv6Address]:
    yield from (ipaddress.IPv6Address(0), ipaddress.IPv6Address("::1"))
    while True:
        yield ipaddress.IPv6Address(random.getrandbits(128))


def random_ipv4_networks() -> Iterator[ipaddress.IPv4Network]:
    while True:
        yield ipaddress.IPv4Network((random.getrandbits(32), random.randint(0, 32)), strict=False)


def random_ipv6_networks() -> Iterator[ipaddress.IPv6Network]:
    while True:
        yield ipaddress.IPv6Network((random.getrandbits(128), random.randint(0, 128)), strict=False)


def random_fractions() -> Iterator[Fraction]:
    yield from (Fraction(0), Fraction(1, 3), Fraction(-7, 2))
    while True:
        yield Fraction(random.randint(-1000, 1000), random.randint(1, 1000))


BASIC_TYPES: Final = (int, str, float, bool, bytes, complex, list, tuple, dict, set, frozenset, type(None))


def accepts_candidate_types(predicate: Predicate[Any]) -> Iterator[type]:
    """Return the types to try for accepts_p: the predicate's own class, if it has one, and the basic types."""
    klass: Any  # a tuple too, for e.g. issubclass_p((int, str))
    try:
        klass = predicate.klass
    except NotImplementedError:
        klass = ()
    klasses = klass if isinstance(klass, tuple) else (klass,)
    own = (k for k in klasses if isinstance(k, type) and k not in (Any, type(Any)))
    return iter(dict.fromkeys([*own, *BASIC_TYPES]))
