import inspect
import math
import random
import sys
from collections.abc import Hashable, Iterable, Iterator, Sequence
from contextlib import suppress
from datetime import datetime, timedelta
from functools import partial, singledispatch
from inspect import Parameter, Signature, getmembers, isfunction, signature
from itertools import chain, cycle, islice, repeat
from types import UnionType
from typing import (
    Annotated,
    Any,
    Final,
    Protocol,
    SupportsAbs,
    SupportsBytes,
    SupportsFloat,
    SupportsIndex,
    SupportsInt,
    get_args,
)
from uuid import UUID

import exrex  # type: ignore
from more_itertools import (
    chunked,
    first,
    flatten,
    powerset_of_sets,
    random_combination_with_replacement,
    random_permutation,
    take,
)

from predicate import generate_false
from predicate.accepts_predicate import AcceptsPredicate
from predicate.all_nodes_predicate import AllNodesPredicate
from predicate.all_predicate import AllPredicate
from predicate.always_false_predicate import AlwaysFalsePredicate, always_false_p
from predicate.always_true_predicate import AlwaysTruePredicate, always_true_p
from predicate.and_predicate import AndPredicate
from predicate.any_predicate import AnyPredicate
from predicate.comp_predicate import CompPredicate
from predicate.compile_predicate import CompiledPredicate
from predicate.contains_predicate import ContainsPredicate
from predicate.count_predicate import CountPredicate
from predicate.dict_of_predicate import DictOfPredicate, is_dict_of_p
from predicate.divisibility_predicate import CoprimeWithPredicate, DivisibleByPredicate, IsFactorOfPredicate
from predicate.eq_predicate import EqPredicate, eq_p
from predicate.exactly_predicate import ExactlyPredicate
from predicate.exception_predicate import ExceptionPredicate
from predicate.frozendict_of_predicate import FrozenDictOfPredicate
from predicate.frozenset_of_predicate import FrozenSetOfPredicate
from predicate.function_predicate import FnPredicate
from predicate.ge_predicate import GePredicate, ge_p
from predicate.generator.helpers import (
    FILTER_ATTEMPTS,
    NoValuesFoundError,
    accepts_candidate_types,
    default_length_p,
    evaluate_comp,
    function_with_signature,
    generate_anys,
    generate_datetimes,
    generate_floats,
    generate_ints,
    generate_lambda,
    generate_strings,
    ignore_unknown_kwargs,
    random_anys,
    random_bools,
    random_counters_around,
    random_datetimes,
    random_dicts,
    random_equal_sets,
    random_first_from_iterables,
    random_floats,
    random_ints,
    random_iterables,
    random_lambdas,
    random_lengths,
    random_lists,
    random_named_tuples,
    random_partitions,
    random_predicates,
    random_predicates_like,
    random_sets,
    random_strings,
    random_strings_greater,
    random_strings_lower,
    random_values_of_type,
    sample_optional_fields,
    satisfying,
    set_from_list,
    set_operation_candidates,
    unused_name,
    values_or_nothing,
    with_parameters,
)
from predicate.generator.random_stdlib import random_uuids, random_uuids_between
from predicate.gt_predicate import GtPredicate
from predicate.has_key_predicate import HasKeyPredicate
from predicate.has_length_predicate import HasLengthPredicate
from predicate.has_path_predicate import HasPathPredicate
from predicate.implements_protocol_predicate import ImplementsProtocolPredicate, protocol_members
from predicate.implies import Implies
from predicate.implies_predicate import ImpliesPredicate
from predicate.in_predicate import InPredicate
from predicate.is_async_predicate import IsAsyncPredicate
from predicate.is_callable_predicate import IsCallablePredicate
from predicate.is_close_predicate import IsClosePredicate
from predicate.is_falsy_predicate import IsFalsyPredicate
from predicate.is_instance_predicate import IsInstancePredicate, is_int_p, is_list_p
from predicate.is_lambda_predicate import IsLambdaPredicate
from predicate.is_named_tuple_predicate import IsNamedTuplePredicate
from predicate.is_none_predicate import IsNonePredicate
from predicate.is_not_none_predicate import IsNotNonePredicate
from predicate.is_partial_predicate import IsPartialPredicate
from predicate.is_predicate import IsPredicate
from predicate.is_predicate_of_p import IsPredicateOfPredicate
from predicate.is_protocol_predicate import IsProtocolPredicate
from predicate.is_regex_predicate import IsRegexPredicate
from predicate.is_same_predicate import IsSamePredicate
from predicate.is_subclass_predicate import IsSubclassPredicate
from predicate.is_truthy_predicate import IsTruthyPredicate
from predicate.items_predicate import ItemsPredicate
from predicate.juxt_predicate import JuxtPredicate
from predicate.keys_predicate import KeysPredicate
from predicate.le_predicate import LePredicate
from predicate.list_of_predicate import ListOfPredicate, is_list_of_p
from predicate.lt_predicate import LtPredicate
from predicate.match_predicate import MatchPredicate
from predicate.ne_predicate import NePredicate
from predicate.not_in_predicate import NotInPredicate
from predicate.not_predicate import NotPredicate
from predicate.optimizer.predicate_optimizer import optimize
from predicate.optional_predicate import OptionalPredicate
from predicate.or_predicate import OrPredicate
from predicate.plus_predicate import PlusPredicate
from predicate.predicate import Predicate
from predicate.property_predicate import PropertyPredicate
from predicate.raises_predicate import RaisesPredicate
from predicate.range_predicate import GeLePredicate, GeLtPredicate, GtLePredicate, GtLtPredicate, ge_le_p
from predicate.recur_predicate import RecurPredicate
from predicate.reduce_predicate import ReducePredicate
from predicate.regex_predicate import RegexPredicate
from predicate.repeat_predicate import RepeatPredicate
from predicate.same_signature_predicate import SameSignaturePredicate, same_signature_p
from predicate.set_of_predicate import SetOfPredicate
from predicate.set_operation_predicates import SetOperationPredicate
from predicate.set_predicates import (
    EqualsSetPredicate,
    IntersectsPredicate,
    IsPartitionOfPredicate,
    IsRealSubsetPredicate,
    IsRealSupersetPredicate,
    IsSubsetPredicate,
    IsSupersetPredicate,
    MultisetSubsetPredicate,
)
from predicate.spec.is_valid_spec_predicate import IsValidSpecPredicate
from predicate.star_predicate import StarPredicate
from predicate.struct_predicate import StructPredicate
from predicate.tee_predicate import TeePredicate
from predicate.tuple_of_predicate import TupleOfPredicate
from predicate.type_var_predicate import ConstrainedTypeVarPredicate, FreeTypeVarPredicate
from predicate.unique_predicate import UniquePredicate
from predicate.values_predicate import ValuesPredicate
from predicate.xor_predicate import XorPredicate


@ignore_unknown_kwargs
@singledispatch
def generate_true(predicate: Predicate[Any], **_kwargs: Any) -> Iterator[Any]:
    """Generate values that satisfy this predicate."""
    raise ValueError(f"Please register generator for correct predicate type: {predicate}")


@generate_true.register(AcceptsPredicate)
def generate_accepts(predicate: AcceptsPredicate[Any]) -> Iterator[Any]:
    yield from cycle([t for t in accepts_candidate_types(predicate.predicate) if predicate(t)])


@generate_true.register(AllPredicate)
def generate_all_p(all_predicate: AllPredicate[Any], *, length_p: Predicate[int] = default_length_p) -> Iterator[Any]:
    predicate = all_predicate.predicate

    for max_length in random_lengths(length_p):
        # One empty value, not an empty tuple, set and list in a row
        yield from _all_p_values(predicate, max_length) if max_length else [[]]


def _all_p_values(predicate: Predicate[Any], max_length: int) -> Iterator[Any]:
    values = take(max_length, generate_true(predicate))
    if not values:
        # The item predicate has no values (e.g. ge_lt_p(0, 0)): only an empty collection satisfies all_p
        yield []
        return
    yield random_combination_with_replacement(values, max_length)

    values = take(max_length, generate_true(predicate))
    # isinstance(value, Hashable) isn't enough: a tuple is Hashable even when its items aren't
    if all(_is_hashable(value) for value in values):
        yield set(random_combination_with_replacement(values, max_length))

    values = take(max_length, generate_true(predicate))
    yield list(random_combination_with_replacement(values, max_length))


def _is_hashable(value: Any) -> bool:
    try:
        hash(value)
    except TypeError:
        return False
    return True


default_any_length_p: Final = ge_le_p(lower=1, upper=10)


@generate_true.register(AnyPredicate)
def generate_any_p(
    any_predicate: AnyPredicate[Any], *, length_p: Predicate[int] = default_any_length_p
) -> Iterator[Any]:
    predicate = any_predicate.predicate

    valid_lengths = generate_true(length_p)

    while True:
        length = next(valid_lengths)

        nr_true_values = random.randint(1, length) if length > 1 else 1
        nr_false_values = length - nr_true_values

        false_values = take(nr_false_values, generate_false(predicate))
        true_values = take(nr_true_values, generate_true(predicate))
        if not true_values:
            return  # the item predicate has no values (e.g. ge_lt_p(0, 0)), so no iterable satisfies any_p

        combined_values = false_values + true_values

        yield random_permutation(combined_values)
        yield from set_from_list(combined_values)


@generate_true.register
def generate_free_type_var(_predicate: FreeTypeVarPredicate, **_kwargs: Any) -> Iterator[Any]:
    # One kind of value per stream, and each generated collection draws from a fresh stream:
    # list[T] is never a mix of e.g. datetimes and floats, which a sort function can't compare (#375)
    yield from random.choice((random_bools, random_ints, random_strings, random_floats, random_datetimes))()


@generate_true.register
def generate_constrained_type_var(predicate: ConstrainedTypeVarPredicate, **_kwargs: Any) -> Iterator[Any]:
    # T is exactly one of its constraints per call, so a list[T] is all ints or all strs, not both (#375)
    # ponytail: with 3+ constraints the nested choice favours the last one, uniform would need the full list
    yield from generate_true(random.choice((predicate.left, predicate.right)))


@generate_true.register
def generate_always_true(_predicate: AlwaysTruePredicate, **_kwargs: Any) -> Iterator[Any]:
    yield from random_anys()


@generate_true.register(ExceptionPredicate)
def generate_exception(_predicate: ExceptionPredicate[Any]) -> Iterator[Any]:
    yield from []


@generate_true.register(AndPredicate)
def generate_and[T](predicate: AndPredicate[T]) -> Iterator[T]:
    if optimize(predicate) == always_false_p:
        yield from []
        return

    attempts = 100
    _sentinel = object()

    left_values = generate_true(predicate.left)
    right_values = generate_true(predicate.right)
    first_left = next((item for item in islice(left_values, attempts) if predicate.right(item)), _sentinel)
    first_right = next((item for item in islice(right_values, attempts) if predicate.left(item)), _sentinel)

    iterables = []
    if first_left is not _sentinel:
        iterables.append(chain([first_left], satisfying(left_values, predicate.right, attempts)))
    if first_right is not _sentinel:
        # Both sides often start with the same edge case, e.g. []: yield it once (#356)
        head = [] if first_right == first_left else [first_right]
        iterables.append(chain(head, satisfying(right_values, predicate.left, attempts)))

    if not iterables:
        raise NoValuesFoundError(f"Couldn't generate values that satisfy {predicate}")

    yield from random_first_from_iterables(*iterables)


@generate_true.register(EqPredicate)
def generate_eq[T](predicate: EqPredicate[T], **_kwargs: Any) -> Iterator[T]:
    yield from repeat(predicate.v)


@generate_true.register
def generate_always_false(_predicate: AlwaysFalsePredicate) -> Iterator[Any]:
    yield from []


@generate_true.register(GeLePredicate)
def generate_ge_le(predicate: GeLePredicate[Any]) -> Iterator[Any]:
    match lower := predicate.lower, upper := predicate.upper:
        case datetime(), _:
            yield from random_datetimes(lower=lower, upper=upper)
        case int(), _:
            yield from random_ints(lower=lower, upper=upper)
        case float(), _:
            yield from random_floats(lower=lower, upper=upper)
        case _:
            raise ValueError(f"Can't generate for type {type(lower)}")


@generate_true.register(GeLtPredicate)
def generate_ge_lt(predicate: GeLtPredicate[Any]) -> Iterator[Any]:
    match lower := predicate.lower, upper := predicate.upper:
        case datetime(), _:
            yield from random_datetimes(lower=lower, upper=upper - timedelta(seconds=1))
        case int(), _:
            yield from random_ints(lower=lower, upper=upper - 1)
        case float(), _:
            yield from random_floats(lower=lower, upper=upper - 0.01)  # TODO
        case _:
            raise ValueError(f"Can't generate for type {type(lower)}")


@generate_true.register(GtLePredicate)
def generate_gt_le(predicate: GtLePredicate[Any]) -> Iterator[Any]:
    match lower := predicate.lower, upper := predicate.upper:
        case datetime(), _:
            yield from random_datetimes(lower=lower + timedelta(seconds=1), upper=upper)
        case int(), _:
            yield from random_ints(lower=lower + 1, upper=upper)
        case float(), _:
            yield from random_floats(lower=lower + 0.01, upper=upper)
        case _:
            raise ValueError(f"Can't generate for type {type(lower)}")


@generate_true.register(GtLtPredicate)
def generate_gt_lt(predicate: GtLtPredicate[Any]) -> Iterator[Any]:
    match lower := predicate.lower, upper := predicate.upper:
        case datetime(), _:
            yield from random_datetimes(lower=lower + timedelta(seconds=1), upper=upper - timedelta(seconds=1))
        case int(), _:
            yield from random_ints(lower=lower + 1, upper=upper - 1)
        case float(), _:
            yield from random_floats(lower=lower + 0.01, upper=upper - 0.01)  # TODO
        case _:
            raise ValueError(f"Can't generate for type {type(lower)}")


@generate_true.register(DivisibleByPredicate)
def generate_divisible_by(predicate: DivisibleByPredicate) -> Iterator[Any]:
    yield from (k * predicate.n for k in random_ints(lower=-1000, upper=1000))


@generate_true.register(CoprimeWithPredicate)
def generate_coprime_with(predicate: CoprimeWithPredicate) -> Iterator[Any]:
    yield from satisfying(random_ints(), predicate, FILTER_ATTEMPTS)


@generate_true.register(IsFactorOfPredicate)
def generate_is_factor_of(predicate: IsFactorOfPredicate) -> Iterator[Any]:
    n = abs(predicate.n)
    if n == 0:
        yield from satisfying(random_ints(), predicate, FILTER_ATTEMPTS)
    else:
        # ponytail: trial division up to sqrt(n), sample divisors if huge n matters
        small = [d for d in range(1, math.isqrt(n) + 1) if n % d == 0]
        divisors = [s * d for d in small for s in (1, -1)] + [s * n // d for d in small for s in (1, -1)]
        while True:
            yield random.choice(divisors)


@generate_true.register(GePredicate)
def generate_ge(predicate: GePredicate[Any], **_kwargs: Any) -> Iterator[Any]:
    match v := predicate.v:
        case datetime():
            yield from random_datetimes(lower=predicate.v)
        case float():
            yield from random_floats(lower=predicate.v)
        case int():
            yield v
            yield from random_ints(lower=predicate.v)
        case str():
            yield v
            yield from random_strings_greater(v)
        case UUID():
            yield from random_uuids_between(lower=v.int)
        case _:
            raise ValueError(f"Can't generate for type {type(v)}")


@generate_true.register(GtPredicate)
def generate_gt(predicate: GtPredicate[Any]) -> Iterator[Any]:
    match v := predicate.v:
        case datetime():
            yield from random_datetimes(lower=predicate.v + timedelta(seconds=1))
        case float():
            yield from random_floats(lower=predicate.v + sys.float_info.epsilon)
        case int():
            yield v + 1
            yield from random_ints(lower=predicate.v + 1)
        case str():
            yield from random_strings_greater(v)
        case UUID():
            yield from random_uuids_between(lower=v.int + 1)
        case _:
            raise ValueError(f"Can't generate for type {type(v)}")


@generate_true.register(IsClosePredicate)
def generate_is_close_p(predicate: IsClosePredicate[Any]) -> Iterator[Any]:
    yield from repeat(predicate.target)


@generate_true.register(HasKeyPredicate)
def generate_has_key(predicate: HasKeyPredicate[Any]) -> Iterator[Any]:
    keys = generate_true(predicate.key_p)
    yield from (d | {key: v} for d, v, key in zip(random_dicts(), random_anys(), keys, strict=False))


@generate_true.register(ItemsPredicate)
def generate_items(predicate: ItemsPredicate[Any]) -> Iterator[Any]:
    # Keep the (key, value) pairs of the collections the inner predicate generates; verify, as other elements are dropped
    candidates = (
        {e[0]: e[1] for e in items if isinstance(e, tuple) and len(e) == 2 and isinstance(e[0], Hashable)}
        for items in islice(generate_true(predicate.predicate), FILTER_ATTEMPTS)
        if isinstance(items, Iterable)
    )
    yield from (d for d in candidates if predicate(d))


@generate_true.register(KeysPredicate)
def generate_keys(predicate: KeysPredicate[Any]) -> Iterator[Any]:
    # Generate key collections for the inner predicate; the values are arbitrary
    candidates = (
        dict.fromkeys(keys, 0)
        for keys in islice(generate_true(predicate.predicate), FILTER_ATTEMPTS)
        if isinstance(keys, Iterable)
    )
    yield from (d for d in candidates if predicate(d))


@generate_true.register(ValuesPredicate)
def generate_values(predicate: ValuesPredicate[Any]) -> Iterator[Any]:
    # Generate value collections for the inner predicate; the keys are arbitrary
    candidates = (
        dict(enumerate(values))
        for values in islice(generate_true(predicate.predicate), FILTER_ATTEMPTS)
        if isinstance(values, Iterable)
    )
    yield from (d for d in candidates if predicate(d))


@generate_true.register(HasLengthPredicate)
def generate_has_length(predicate: HasLengthPredicate[Any], *, value_p: Predicate[Any] = is_int_p) -> Iterator[Any]:
    yield from random_iterables(length_p=predicate.length_p, value_p=value_p)


@generate_true.register(UniquePredicate)
def generate_unique(predicate: UniquePredicate[Any], *, value_p: Predicate[Any] = is_int_p) -> Iterator[Any]:
    yield []
    candidates = generate_true(value_p)
    for size in cycle((1, 2, 3, 4)):
        batch = take(size, candidates)
        if not batch:
            return
        # A bounded batch also makes progress if the source repeats the same key.
        values_by_key: dict[object, Any] = {}
        for value in batch:
            key = value if predicate.key is None else predicate.key(value)
            with suppress(TypeError):  # an unhashable key can't be deduplicated: skip the value
                values_by_key.setdefault(key, value)
        yield list(values_by_key.values())


def _create_value_predicate(path: Sequence[Predicate[Any]]) -> Predicate[Any]:
    match path:
        case [head]:
            return head
        case [root, *rest] if root == is_list_p:
            valid_value = _create_value_predicate(rest)
            return is_list_of_p(valid_value)
        case [root, *rest]:
            # No key to build the path with (e.g. always_false_p): then no value can have this path
            if not (valid_keys := take(1, generate_true(root))):
                return always_false_p
            return is_dict_of_p((eq_p(valid_keys[0]), _create_value_predicate(rest)))
        case []:
            return always_true_p
        case _:
            raise ValueError("Unreachable")


@generate_true.register(HasPathPredicate)
def generate_has_path(predicate: HasPathPredicate[Any]) -> Iterator[Any]:
    root, *rest = predicate.path

    valid_value = _create_value_predicate(rest)

    for valid_key in generate_true(root):
        # eq_p: a generated key such as True or 0 would be taken for a predicate otherwise
        dicts = generate_true(is_dict_of_p((eq_p(valid_key), valid_value)), length_p=ge_p(1))
        # The value predicate doesn't depend on the key: when it has no values at all, no other key will help either
        if not (first_dicts := take(1, dicts)):
            return
        yield from chain(first_dicts, dicts)


@generate_true.register(LePredicate)
def generate_le(predicate: LePredicate[Any]) -> Iterator[Any]:
    match v := predicate.v:
        case datetime():
            yield from random_datetimes(upper=predicate.v)
        case float():
            yield from random_floats(upper=predicate.v)
        case int():
            yield v
            yield from random_ints(upper=predicate.v)
        case str():
            yield v
            yield from random_strings_lower(v)
        case UUID():
            yield from random_uuids_between(upper=v.int)
        case _:
            raise ValueError(f"Can't generate for type {type(v)}")


@generate_true.register(IsSubsetPredicate)
def generate_subset(predicate: IsSubsetPredicate[Any]) -> Iterator[Any]:
    yield from powerset_of_sets(predicate.v)


@generate_true.register(IsRealSubsetPredicate)
def generate_real_subset(predicate: IsRealSubsetPredicate[Any]) -> Iterator[Any]:
    yield from (v for v in powerset_of_sets(predicate.v) if v != predicate.v)


@generate_true.register(IsSupersetPredicate)
def generate_superset(predicate: IsSupersetPredicate[Any]) -> Iterator[Any]:
    yield from (predicate.v | extra for extra in random_sets())


@generate_true.register(IsRealSupersetPredicate)
def generate_real_superset(predicate: IsRealSupersetPredicate[Any]) -> Iterator[Any]:
    yield from (candidate for extra in random_sets() if (candidate := predicate.v | extra) > predicate.v)


@generate_true.register(IntersectsPredicate)
def generate_intersects(predicate: IntersectsPredicate[Any]) -> Iterator[Any]:
    if not predicate.v:
        return
    elements = list(predicate.v)
    yield from (extra | {random.choice(elements)} for extra in random_sets())


@generate_true.register(SetOperationPredicate)
def generate_set_operation(predicate: SetOperationPredicate[Any]) -> Iterator[Any]:
    # Seed with inputs derived from what the inner predicate accepts, so e.g. difference_p(v, eq_p({100})) works
    candidates = set_operation_candidates(predicate.v, generate_true(predicate.predicate))
    yield from satisfying(candidates, predicate, FILTER_ATTEMPTS)


@generate_true.register(EqualsSetPredicate)
def generate_equals_set(predicate: EqualsSetPredicate[Any]) -> Iterator[Any]:
    yield from random_equal_sets(predicate.v)


@generate_true.register(MultisetSubsetPredicate)
def generate_multiset_subset(predicate: MultisetSubsetPredicate[Any]) -> Iterator[Any]:
    yield from satisfying(random_counters_around(predicate.v), predicate, FILTER_ATTEMPTS)


@generate_true.register(IsPartitionOfPredicate)
def generate_is_partition_of(predicate: IsPartitionOfPredicate[Any]) -> Iterator[Any]:
    yield from (random.choice((list, tuple, set))(partition) for partition in random_partitions(predicate.v))


@generate_true.register(CompPredicate)
def generate_comp_p(predicate: CompPredicate[Any, Any]) -> Iterator[Any]:
    # fn can't be inverted, so filter random values; inputs that make fn raise are skipped
    yield from satisfying(random_anys(), lambda value: evaluate_comp(predicate, value) is True, FILTER_ATTEMPTS)


@generate_true.register(FnPredicate)
def generate_fn_p(predicate: FnPredicate[Any]) -> Iterator[Any]:
    yield from predicate.generate_true_fn()


@generate_true.register(ContainsPredicate)
def generate_contains(predicate: ContainsPredicate) -> Iterator[str]:
    for prefix, suffix in zip(random_strings(), random_strings(), strict=True):
        yield prefix + predicate.substring + suffix


@generate_true.register(InPredicate)
def generate_in[T](predicate: InPredicate[T]) -> Iterator[T]:
    if isinstance(predicate.v, Iterable):
        yield from cycle(predicate.v)
        return
    raise ValueError(f"Can't generate true values for type {predicate.v.__class__.__name__}")


@generate_true.register(LtPredicate)
def generate_lt(predicate: LtPredicate[Any]) -> Iterator[Any]:
    match v := predicate.v:
        case datetime():
            yield from random_datetimes(upper=predicate.v - timedelta(seconds=1))
        case float():
            yield from random_floats(upper=predicate.v - sys.float_info.epsilon)
        case int():
            yield v - 1
            yield from random_ints(upper=predicate.v - 1)
        case str():
            yield from random_strings_lower(v)
        case UUID():
            yield from random_uuids_between(upper=v.int - 1)
        case _:
            raise ValueError(f"Can't generate for type {type(v)}")


@generate_true.register(NePredicate)
def generate_ne[T](predicate: NePredicate[T]) -> Iterator[T]:
    klass = type(predicate.v)
    yield from (value for value in random_values_of_type(klass=klass) if value != predicate.v)


@generate_true.register(IsNonePredicate)
def generate_none(_predicate: IsNonePredicate[Any]) -> Iterator[None]:
    yield from repeat(None)


@generate_true.register(IsRegexPredicate)
def generate_is_regex(predicate: IsRegexPredicate[Any]) -> Iterator[Any]:
    yield from generate_strings(predicate)


@generate_true.register(IsProtocolPredicate)
def generate_is_protocol(_predicate: IsProtocolPredicate[Any]) -> Iterator[Any]:
    yield from cycle([Protocol, SupportsAbs, SupportsBytes, SupportsFloat, SupportsIndex, SupportsInt])


@generate_true.register(ImplementsProtocolPredicate)
def generate_implements_protocol(predicate: ImplementsProtocolPredicate[Any]) -> Iterator[Any]:
    protocol = predicate.protocol
    members = protocol_members(protocol)
    methods = {
        name: generate_true(same_signature_p(method))
        for name, method in getmembers(protocol, isfunction)
        if name in members
    }
    # Data members only need to exist on the class, so None will do
    while True:
        attributes = {name: next(methods[name]) if name in methods else None for name in members}
        yield type(f"{protocol.__name__}Implementation", (), attributes)


@generate_true.register(RecurPredicate)
def generate_recur(predicate: RecurPredicate[Any], *, length_p: Predicate[int] = default_length_p) -> Iterator[Any]:
    # One stream of start values, so every sequence can start with a different value (and type)
    starts = values_or_nothing(generate_true(predicate.predicate_1))

    lengths = random_lengths(length_p)
    if not predicate.empty:
        # Bounded: a length_p that only allows 0 (e.g. eq_p(0)) gives no sequence at all, so it ends instead of spinning
        lengths = satisfying(lengths, lambda length: length > 0, FILTER_ATTEMPTS)

    for length, start in zip(lengths, starts, strict=False):
        yield recur_values(predicate, length, start) if length > 0 else []


def recur_values(predicate: RecurPredicate[Any], length: Annotated[int, ge_p(0)], start: Any) -> list[Any]:
    def chain_values(x: Any) -> Iterator[Any]:
        while True:
            yield x
            # Each next value must satisfy the predicate built from its predecessor; when there is none (e.g. nothing
            # is lower than the empty string) the sequence ends here, which is shorter but still valid
            successors = take(1, values_or_nothing(generate_true(predicate.predicate_n(x))))
            if not successors:
                return
            [x] = successors

    return take(length, chain_values(start))


@generate_true.register(IsValidSpecPredicate)
def generate_is_valid_spec(predicate: IsValidSpecPredicate) -> Iterator[Any]:
    from predicate.spec.annotation import param_predicate
    from predicate.spec.hints import resolved_signature
    from predicate.spec.spec_checking import needs_spec_predicate

    sig = resolved_signature(predicate.function)
    params = list(sig.parameters.values())

    def spec(params: Sequence[Parameter], ret: bool) -> dict[str, Any]:
        args = {p.name: always_true_p if needs_spec_predicate(p) else param_predicate(p) for p in params}
        return {"args": args} | ({"ret": always_true_p} if ret else {})

    # Annotated parameters and the return type may be left out of the spec, or named with their own annotation
    named = spec(params, ret=True)
    required = spec([p for p in params if needs_spec_predicate(p)], ret=sig.return_annotation is sig.empty)
    yield from cycle([named, required])


@generate_true.register(SameSignaturePredicate)
def generate_same_signature(predicate: SameSignaturePredicate[Any]) -> Iterator[Any]:
    sig = signature(predicate.function, eval_str=True)
    kinds = {p.kind for p in sig.parameters.values()}

    optional = Parameter(unused_name(sig), Parameter.KEYWORD_ONLY, default=None)
    var_args = [
        Parameter(name, kind)
        for name, kind in (("args", Parameter.VAR_POSITIONAL), ("kwargs", Parameter.VAR_KEYWORD))
        if kind not in kinds and name not in sig.parameters
    ]
    # Any is compatible with every type, for both parameters and return type
    any_types = sig.replace(
        parameters=[p.replace(annotation=Any) for p in sig.parameters.values()], return_annotation=Any
    )

    signatures = [sig, with_parameters(sig, optional), with_parameters(sig, *var_args), any_types]
    yield from cycle(function_with_signature(s) for s in signatures)


@generate_true.register(NotPredicate)
def generate_not[T](predicate: NotPredicate[T]) -> Iterator[T]:
    from predicate import generate_false

    yield from generate_false(predicate.predicate)


def _generator_for_item(item: Any, predicate: NotInPredicate[Any]) -> Iterator[Any]:
    match item:
        case datetime():
            return generate_datetimes(predicate)
        case float():
            return generate_floats(predicate)
        case int():
            return generate_ints(predicate)
        case str():
            return generate_strings(predicate)
        case UUID():
            return (uuid for uuid in random_uuids() if predicate(uuid))
        case _:
            raise ValueError(f"Can't generate for type {type(item)}")


@generate_true.register(NotInPredicate)
def generate_not_in[T](predicate: NotInPredicate[T]) -> Iterator[T]:
    if isinstance(predicate.v, Iterable):
        generators = {type(item): _generator_for_item(item, predicate) for item in predicate.v}
        if generators:
            yield from random_first_from_iterables(*generators.values())
        else:
            # Nothing is in an empty container, so any value is not in it
            yield from random_anys()


@generate_true.register(IsNotNonePredicate)
def generate_not_none(predicate: IsNotNonePredicate[Any]) -> Iterator[Any]:
    yield from generate_anys(predicate)


@generate_true.register(CompiledPredicate)
def generate_compiled(predicate: CompiledPredicate[Any], **kwargs: Any) -> Iterator[Any]:
    yield from generate_true(predicate.predicate, **kwargs)


@generate_true.register(OrPredicate)
def generate_or[T](predicate: OrPredicate[T]) -> Iterator[T]:
    yield from random_first_from_iterables(generate_true(predicate.left), generate_true(predicate.right))


@generate_true.register(Implies)
def generate_implies[T](predicate: Implies[T]) -> Iterator[T]:
    # p => q is ~p | q
    yield from generate_true(~predicate.left | predicate.right)


@generate_true.register(ImpliesPredicate)
def generate_implies_p[T](predicate: ImpliesPredicate[T]) -> Iterator[T]:
    other = predicate.predicate
    # An 'and' implies each of its parts, false implies everything; the filter keeps the result honest
    implying = random_first_from_iterables(
        repeat(other),
        repeat(always_false_p),
        (other & p for p in random_predicates_like(other)),
        (p & other for p in random_predicates_like(other)),
        satisfying(random_predicates_like(other), predicate, FILTER_ATTEMPTS),
    )
    yield from satisfying(implying, predicate, FILTER_ATTEMPTS)


@generate_true.register(ReducePredicate)
def generate_reduce_p(predicate: ReducePredicate[Any]) -> Iterator[Any]:
    yield []


@generate_true.register(RegexPredicate)
def generate_regex(predicate: RegexPredicate[Any]) -> Iterator[Any]:
    yield from exrex.generate(predicate.pattern)


@generate_true.register(IsFalsyPredicate)
def generate_falsy(_predicate: IsFalsyPredicate[Any]) -> Iterator[Any]:
    yield from cycle((False, 0, (), "", {}))


@generate_true.register(IsTruthyPredicate)
def generate_truthy(_predicate: IsTruthyPredicate[Any]) -> Iterator[Any]:
    yield from cycle((True, 1, "true", frozenset({1}), 3.14))


@generate_true.register(IsPredicateOfPredicate)
def generate_predicate_of(predicate: IsPredicateOfPredicate[Any], **kwargs: Any) -> Iterator[Any]:
    yield from random_predicates(**({"max_depth": predicate.max_depth} | kwargs), klass=predicate.predicate_klass)


@generate_true.register(AllNodesPredicate)
def generate_all_nodes(predicate: AllNodesPredicate[Any], **kwargs: Any) -> Iterator[Any]:
    # ponytail: filters random trees, so a node predicate that random_predicates rarely builds gives few or no values
    nodes = satisfying(generate_true(predicate.predicate), lambda value: isinstance(value, Predicate), FILTER_ATTEMPTS)
    trees = random_predicates(**({"max_depth": 3} | kwargs))
    yield from satisfying(random_first_from_iterables(nodes, trees), predicate, FILTER_ATTEMPTS)


@generate_true.register(IsInstancePredicate)
def generate_is_instance_p(predicate: IsInstancePredicate[Any], **kwargs: Any) -> Iterator[Any]:
    from predicate.generator.generate_instances import generate_instances_of

    # One of several classes: mix the values of each of them
    generators = (generate_instances_of(annotation, kwargs) for annotation in predicate.instance_klass)
    yield from random_first_from_iterables(*generators)


_NO_ANNOTATION: Final = object()


def _annotation(predicate: Predicate[Any]) -> Any:
    return first(generate_true(predicate), _NO_ANNOTATION)


@generate_true.register(IsCallablePredicate)
def generate_is_callable_p(predicate: IsCallablePredicate[Any]) -> Iterator[Any]:
    *params, return_type = (_annotation(p) for p in (*predicate.params, predicate.return_type))
    if any(annotation is _NO_ANNOTATION for annotation in (*params, return_type)):
        return  # a parameter or return predicate that nothing satisfies: no callable can satisfy this one either
    arg_names = [f"arg{i}" for i in range(len(params))]
    fn = generate_lambda(arg_names)
    fn.__annotations__ = dict(zip(arg_names, params, strict=True)) | {"return": return_type}
    while True:
        yield fn


@generate_true.register(IsPartialPredicate)
def generate_is_partial_p(predicate: IsPartialPredicate[Any]) -> Iterator[Any]:
    while True:
        n = random.randint(0, 3) if predicate.nr_of_parameters is None else predicate.nr_of_parameters
        # one extra parameter that partial binds, leaving n
        sig = Signature([Parameter(f"p{i}", Parameter.POSITIONAL_OR_KEYWORD) for i in range(n + 1)])
        yield partial(function_with_signature(sig), None)


@generate_true.register(IsAsyncPredicate)
def generate_is_async_p(predicate: IsAsyncPredicate[Any]) -> Iterator[Any]:
    async def _async_fn() -> None:
        pass

    while True:
        yield _async_fn


@generate_true.register(IsNamedTuplePredicate)
def generate_is_named_tuple_p(_predicate: IsNamedTuplePredicate[Any]) -> Iterator[Any]:
    yield from random_named_tuples()


@generate_true.register(IsLambdaPredicate)
def generate_is_lambda_p(predicate: IsLambdaPredicate[Any]) -> Iterator[Any]:
    nr_of_parameters = predicate.nr_of_parameters
    yield from random_lambdas(nr_of_parameters_p=eq_p(nr_of_parameters or 0))


@generate_true.register
def generate_dict_of_p(dict_of_predicate: DictOfPredicate, **kwargs: Any) -> Iterator[Any]:
    key_value_predicates = dict_of_predicate.key_value_predicates

    candidates = zip(
        *flatten(((generate_true(key_p), generate_true(value_p, **kwargs)) for key_p, value_p in key_value_predicates)),
        strict=False,
    )

    yield from (dict(chunked(candidate, 2)) for candidate in candidates)


@generate_true.register
def generate_frozendict_of_p(frozendict_of_predicate: FrozenDictOfPredicate, **kwargs: Any) -> Iterator[Any]:
    if sys.version_info >= (3, 15):
        dict_of_predicate = frozendict_of_predicate.dict_of_predicate
        yield from (frozendict(d) for d in generate_dict_of_p(dict_of_predicate, **kwargs))  # noqa: F821
    else:
        yield from []


@generate_true.register(ListOfPredicate)
def generate_list_of_p[T](
    list_of_predicate: ListOfPredicate[T], *, length_p: Predicate[int] = default_length_p
) -> Iterator[list[T]]:
    predicate = list_of_predicate.predicate

    for length in random_lengths(length_p):
        true_values = take(length, values_or_nothing(generate_true(predicate)))
        if len(true_values) < length:  # the predicate can't be true that often (#454)
            return
        yield true_values


@generate_true.register(TupleOfPredicate)
def generate_tuple_of_p(tuple_of_predicate: TupleOfPredicate[Any]) -> Iterator[Any]:
    predicates = tuple_of_predicate.predicates

    yield from zip(*(generate_true(predicate) for predicate in predicates), strict=False)


# property names were introduced in Python 3.13
if sys.version_info.minor > 12:

    @generate_true.register(PropertyPredicate)
    def generate_property_p(property_predicate: PropertyPredicate[Any]) -> Iterator[Any]:
        getter = property_predicate.getter

        attributes = {getter.__name__: getter}  # type: ignore[attr-defined,unused-ignore]
        klass = type("Foo", (object,), attributes)

        yield klass


@generate_true.register(SetOfPredicate)
def generate_set_of_p[T](
    set_of_predicate: SetOfPredicate[T], *, length_p: Predicate[int] = default_length_p
) -> Iterator[set[T]]:
    predicate = set_of_predicate.predicate

    lists = (take(length, generate_true(predicate)) for length in random_lengths(length_p))
    # Bounded: a predicate without that many distinct values (e.g. 3 bools) ends the stream instead of searching forever
    for values in satisfying(lists, lambda values: any(True for _ in set_from_list(values)), FILTER_ATTEMPTS):
        yield from set_from_list(values)


@generate_true.register(FrozenSetOfPredicate)
def generate_frozenset_of_p[T](
    frozenset_of_predicate: FrozenSetOfPredicate[T], *, length_p: Predicate[int] = default_length_p
) -> Iterator[frozenset[T]]:
    set_of_predicate: SetOfPredicate[T] = SetOfPredicate(frozenset_of_predicate.predicate)
    yield from (frozenset(s) for s in generate_set_of_p(set_of_predicate, length_p=length_p))


@generate_true.register(XorPredicate)
def generate_xor[T](predicate: XorPredicate[T]) -> Iterator[T]:
    if optimize(predicate) == always_false_p:
        yield from []
    else:
        # Bounded, so a side without such a value ends its stream instead of searching forever
        attempts = 100
        left_and_not_right = satisfying(generate_true(predicate.left), ~predicate.right, attempts)
        right_and_not_left = satisfying(generate_true(predicate.right), ~predicate.left, attempts)
        yield from random_first_from_iterables(left_and_not_right, right_and_not_left)


@generate_true.register(TeePredicate)
def generate_tee(_predicate: TeePredicate[Any]) -> Iterator[Any]:
    yield from random_anys()


@generate_true.register(MatchPredicate)
def generate_match_p(match_predicate: MatchPredicate[Any]) -> Iterator[Any]:
    predicates = match_predicate.predicates

    if not predicates:  # an empty pattern matches every iterable, unless the whole iterable has to match: then only []
        yield from repeat([]) if match_predicate.full_match else random_lists()
        return

    predicate, *rest_predicates = predicates

    match predicate:
        case OptionalPredicate() | PlusPredicate() | StarPredicate() | ExactlyPredicate() | RepeatPredicate():
            yield from generate_true(predicate, predicates=rest_predicates)
        case Predicate():
            if rest_predicates:
                iter_first = generate_true(predicate)
                iter_rest: Iterator[Any] = generate_true(MatchPredicate(predicates=rest_predicates))
                for head, rest in zip(iter_first, iter_rest, strict=False):
                    yield [head] + list(rest)
            else:
                yield from zip(generate_true(predicate), strict=False)


@generate_true.register(ExactlyPredicate)
def generate_exactly_n(
    exactly_predicate: ExactlyPredicate[Any], *, predicates: Sequence[Predicate[Any]]
) -> Iterator[Any]:
    n = exactly_predicate.n

    yield from generate_true(RepeatPredicate(m=n, n=n, predicate=exactly_predicate.predicate), predicates=predicates)


@generate_true.register(RepeatPredicate)
def generate_repeat(repeat_predicate: RepeatPredicate[Any], *, predicates: Sequence[Predicate[Any]]) -> Iterator[Any]:
    predicate = repeat_predicate.predicate

    list_of_predicate = is_list_of_p(predicate=predicate)

    m = repeat_predicate.m
    n = repeat_predicate.n
    length_p = ge_le_p(lower=m, upper=n)

    if predicates:
        iter_first = generate_true(list_of_predicate, length_p=length_p)
        iter_rest = generate_true(MatchPredicate(predicates=predicates))
        for head, rest in zip(iter_first, iter_rest, strict=False):
            yield list(head) + list(rest)
    else:
        yield from generate_true(list_of_predicate, length_p=length_p)


@generate_true.register(StarPredicate)
def generate_star(star_predicate: StarPredicate[Any], *, predicates: Sequence[Predicate[Any]]) -> Iterator[Any]:
    predicate = star_predicate.predicate

    m = 0
    n = 10  # Some reasonable number

    yield from generate_true(RepeatPredicate(m=m, n=n, predicate=predicate), predicates=predicates)


@generate_true.register(PlusPredicate)
def generate_plus(plus_predicate: PlusPredicate[Any], *, predicates: Sequence[Predicate[Any]]) -> Iterator[Any]:
    predicate = plus_predicate.predicate

    m = 1
    n = 10  # Some reasonable number

    yield from generate_true(RepeatPredicate(m=m, n=n, predicate=predicate), predicates=predicates)


@generate_true.register(OptionalPredicate)
def generate_optional(
    optional_predicate: OptionalPredicate[Any], *, predicates: Sequence[Predicate[Any]]
) -> Iterator[Any]:
    predicate = optional_predicate.predicate

    m = 0
    n = 1

    yield from generate_true(RepeatPredicate(m=m, n=n, predicate=predicate), predicates=predicates)


@generate_true.register(CountPredicate)
def generate_count(count_predicate: CountPredicate[Any]) -> Iterator[Any]:
    predicate = count_predicate.predicate
    length_p = count_predicate.length_p

    # only counts that can exist: length_p may also allow negative ones, e.g. ge_p(-5)
    for count in random_lengths(length_p):
        true_values = take(count, values_or_nothing(generate_true(predicate)))
        if len(true_values) < count:  # the predicate can't be true that often
            return

        # lists and tuples keep duplicates, so the count is preserved (sets would not)
        make = random.choice((list, tuple))
        yield make(random_permutation(true_values))

        nr_false = random.randint(1, 5)
        if false_values := take(nr_false, generate_false(predicate)):
            yield make(random_permutation(true_values + false_values))


def _yield_subclasses(klasses: Sequence[type]) -> Iterator[Any]:
    while True:
        candidates = [candidate for klass in klasses for candidate in (klass, *type.__subclasses__(klass))]
        if not candidates:  # e.g. is_subclass_p(()): nothing is a subclass of no class
            return
        # An abstract class (e.g. Predicate) can't be used as a concrete one; keep it if nothing else is left
        yield from [candidate for candidate in candidates if not inspect.isabstract(candidate)] or candidates


@generate_true.register(IsSamePredicate)
def generate_is_same[T](is_same_predicate: IsSamePredicate[T]) -> Iterator[Predicate[T]]:
    yield from repeat(is_same_predicate.predicate)


@generate_true.register(IsSubclassPredicate)
def generate_is_subclass(is_subclass_predicate: IsSubclassPredicate[Any]) -> Iterator[Any]:
    match is_subclass_predicate.class_or_tuple:
        case tuple(klasses):
            yield from _yield_subclasses(list(klasses))
        case UnionType() as union_type:
            yield from _yield_subclasses(list(get_args(union_type)))
        case _ as klass:
            yield from _yield_subclasses([klass])


@generate_true.register(IsPredicate)
def generate_is[T](is_predicate: IsPredicate[T]) -> Iterator[T]:
    yield from repeat(is_predicate.v)


@generate_true.register(JuxtPredicate)
def generate_juxt_p[T](predicate: JuxtPredicate[T]) -> Iterator[T]:
    generators = [generate_true(p) for p in predicate.predicates]
    for gen in cycle(generators):
        candidate = next(gen)
        if predicate(candidate):
            yield candidate


@generate_true.register(RaisesPredicate)
def generate_raises(predicate: RaisesPredicate) -> Iterator[Any]:
    exc_type = predicate.exception_type
    while True:
        yield lambda: (_ for _ in ()).throw(exc_type())


@generate_true.register(StructPredicate)
def generate_struct(predicate: StructPredicate[Any]) -> Iterator[Any]:
    required = predicate.required
    optional = predicate.optional

    dict_of_predicate = DictOfPredicate(key_value_predicates=list(required.items()))
    optional_generators = {key: generate_true(value_p) for key, value_p in optional.items()}
    # Without required keys there is nothing to zip, so start from an endless supply of empty dicts
    required_dicts = generate_dict_of_p(dict_of_predicate) if required else repeat({})

    yield from (d | sample_optional_fields(optional_generators) for d in required_dicts)
