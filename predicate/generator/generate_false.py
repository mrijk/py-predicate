import math
import random
import sys
import warnings
from collections.abc import Hashable, Iterable, Iterator, Mapping, Sequence
from datetime import datetime, timedelta
from functools import singledispatch
from inspect import Parameter, getmembers, isfunction, signature
from itertools import chain, cycle, islice, repeat
from types import UnionType
from typing import Any, Final, get_args
from uuid import UUID

from more_itertools import first, flatten, interleave, interleave_longest, random_permutation, take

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
from predicate.dict_of_predicate import DictOfPredicate
from predicate.divisibility_predicate import CoprimeWithPredicate, DivisibleByPredicate, IsFactorOfPredicate
from predicate.eq_predicate import EqPredicate
from predicate.exactly_predicate import ExactlyPredicate
from predicate.exception_predicate import ExceptionPredicate
from predicate.frozendict_of_predicate import FrozenDictOfPredicate
from predicate.frozenset_of_predicate import FrozenSetOfPredicate
from predicate.function_predicate import FnPredicate
from predicate.ge_predicate import GePredicate
from predicate.generator.helpers import (
    FILTER_ATTEMPTS,
    NoValuesFoundError,
    accepts_candidate_types,
    default_length_p,
    default_size_p,
    evaluate_comp,
    function_with_signature,
    generate_anys,
    ignore_unknown_kwargs,
    random_anys,
    random_counters_around,
    random_datetimes,
    random_dicts,
    random_first_from_iterables,
    random_floats,
    random_hashables,
    random_ints,
    random_iterables,
    random_lambdas,
    random_lengths,
    random_non_hashables,
    random_non_partitions,
    random_predicates,
    random_predicates_like,
    random_sets,
    random_sets_around,
    random_strings,
    random_strings_greater,
    random_strings_lower,
    random_tuples,
    random_values_of_type,
    sample_optional_fields,
    satisfying,
    set_operation_candidates,
    unused_name,
    values_or_nothing,
    with_parameters,
)
from predicate.generator.random_stdlib import random_uuids_between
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
from predicate.is_instance_predicate import IsInstancePredicate, is_int_p
from predicate.is_lambda_predicate import IsLambdaPredicate
from predicate.is_named_tuple_predicate import IsNamedTuplePredicate
from predicate.is_none_predicate import IsNonePredicate
from predicate.is_not_none_predicate import IsNotNonePredicate
from predicate.is_partial_predicate import IsPartialPredicate
from predicate.is_predicate import IsPredicate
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
from predicate.ne_predicate import NePredicate, ne_p
from predicate.not_in_predicate import NotInPredicate
from predicate.not_predicate import NotPredicate
from predicate.optimizer.predicate_optimizer import optimize
from predicate.optional_predicate import OptionalPredicate
from predicate.or_predicate import OrPredicate
from predicate.plus_predicate import PlusPredicate
from predicate.predicate import Predicate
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
from predicate.spec.spec import Spec
from predicate.star_predicate import StarPredicate
from predicate.struct_predicate import StructPredicate
from predicate.tee_predicate import TeePredicate
from predicate.tuple_of_predicate import TupleOfPredicate
from predicate.unique_predicate import UniquePredicate
from predicate.values_predicate import ValuesPredicate
from predicate.xor_predicate import XorPredicate

default_at_least_one_length_p: Final = ge_le_p(lower=1, upper=10)


@ignore_unknown_kwargs
@singledispatch
def generate_false(predicate: Predicate[Any], **kwargs: Any) -> Iterator[Any]:
    """Generate values that don't satisfy this predicate."""
    raise ValueError(f"Please register generator for correct predicate type: {predicate!r}")


@generate_false.register(AcceptsPredicate)
def generate_accepts(predicate: AcceptsPredicate[Any]) -> Iterator[Any]:
    yield from cycle([t for t in accepts_candidate_types(predicate.predicate) if not predicate(t)])


@generate_false.register(AllPredicate)
def generate_all_p(
    all_predicate: AllPredicate[Any], *, length_p: Predicate[int] = default_at_least_one_length_p
) -> Iterator[Any]:
    predicate = all_predicate.predicate

    # No false item exists (e.g. always_true_p), so no iterable is false either (#388)
    if not take(1, generate_false(predicate)):
        return

    while True:
        yield _generate_at_least_one_false(predicate, length_p=length_p)


@generate_false.register(AllNodesPredicate)
def generate_all_nodes(predicate: AllNodesPredicate[Any], **kwargs: Any) -> Iterator[Any]:
    # Non-predicates are false too
    values = random_first_from_iterables(random_predicates(**({"max_depth": 3} | kwargs)), random_anys())
    yield from satisfying(values, lambda value: not predicate(value), FILTER_ATTEMPTS)


@generate_false.register(AnyPredicate)
def generate_any_p(any_predicate: AnyPredicate[Any], length_p: Predicate[int] = default_size_p) -> Iterator[Any]:
    predicate = any_predicate.predicate

    # Lengths >= 0 only, e.g. for length_p=le_p(0), with the empty iterable once and first (#388)
    for length in random_lengths(length_p):
        false_values = take(length, generate_false(predicate))

        yield random_permutation(false_values)


@generate_false.register(AndPredicate)
def generate_and[T](predicate: AndPredicate[T]) -> Iterator[T]:
    if optimize(predicate) != always_true_p:
        yield from random_first_from_iterables(generate_false(predicate.left), generate_false(predicate.right))


@generate_false.register
def generate_always_true(_predicate: AlwaysTruePredicate) -> Iterator[Any]:
    yield from []


@generate_false.register(ExceptionPredicate)
def generate_exception(_predicate: ExceptionPredicate[Any]) -> Iterator[Any]:
    yield from []


@generate_false.register(EqPredicate)
def generate_eq(predicate: EqPredicate[Any]) -> Iterator[Any]:
    match v := predicate.v:
        case bool():
            if not v:
                yield None  # falsy but != False, rules out is_falsy_p
            yield from (value for value in random_anys() if not predicate(value))
        case int():
            yield v + 1
            yield v - 1
            yield from interleave(random_ints(lower=v + 1), random_ints(upper=v - 1))
        case set() | frozenset():
            # Neighbours of v: one element fewer, or one more
            yield from (type(v)(v - {element}) for element in v)
            yield from (type(v)(v | {element}) for element in random_ints() if element not in v)
        case _:
            try:
                yield from (value for value in random_values_of_type(klass=predicate.klass) if not predicate(value))
            except ValueError:
                # No generator for the type of v (tuple, list, dict, None, ...): any other value will do
                yield from (value for value in random_anys() if not predicate(value))


@generate_false.register
def generate_always_false(_predicate: AlwaysFalsePredicate) -> Iterator[Any]:
    yield from random_anys()


@generate_false.register(IsClosePredicate)
def generate_is_close_p(predicate: IsClosePredicate[Any]) -> Iterator[Any]:
    # nan is never close to anything, so there is a false value even when the tolerance covers every sampled float
    yield math.nan
    yield from satisfying(random_floats(), lambda value: not predicate(value), FILTER_ATTEMPTS)


@generate_false.register(HasKeyPredicate)
def generate_has_key(predicate: HasKeyPredicate[Any]) -> Iterator[Any]:
    # Keys that don't satisfy key_p, so no key does; of the type key_p is about, not just str keys
    yield from random_dicts(key_p=~predicate.key_p)


@generate_false.register(ItemsPredicate)
def generate_items(predicate: ItemsPredicate[Any]) -> Iterator[Any]:
    # Keep the (key, value) pairs of the collections the inner predicate generates; verify, as other elements are dropped
    candidates = (
        {e[0]: e[1] for e in items if isinstance(e, tuple) and len(e) == 2 and isinstance(e[0], Hashable)}
        for items in islice(generate_false(predicate.predicate), FILTER_ATTEMPTS)
        if isinstance(items, Iterable)
    )
    yield from (d for d in candidates if not predicate(d))
    yield from satisfying(random_dicts(), lambda d: not predicate(d), FILTER_ATTEMPTS)


@generate_false.register(KeysPredicate)
def generate_keys(predicate: KeysPredicate[Any]) -> Iterator[Any]:
    # Generate key collections for the inner predicate; the values are arbitrary
    candidates = (
        dict.fromkeys(keys, 0)
        for keys in islice(generate_false(predicate.predicate), FILTER_ATTEMPTS)
        if isinstance(keys, Iterable)
    )
    yield from (d for d in candidates if not predicate(d))


@generate_false.register(ValuesPredicate)
def generate_values(predicate: ValuesPredicate[Any]) -> Iterator[Any]:
    # Generate value collections for the inner predicate; the keys are arbitrary
    candidates = (
        dict(enumerate(values))
        for values in islice(generate_false(predicate.predicate), FILTER_ATTEMPTS)
        if isinstance(values, Iterable)
    )
    yield from (d for d in candidates if not predicate(d))


@generate_false.register(HasLengthPredicate)
def generate_has_length(predicate: HasLengthPredicate[Any], *, value_p: Predicate[Any] = is_int_p) -> Iterator[Any]:
    yield from random_iterables(length_p=~predicate.length_p, value_p=value_p)


@generate_false.register(UniquePredicate)
def generate_unique(predicate: UniquePredicate[Any], *, value_p: Predicate[Any] = is_int_p) -> Iterator[Any]:
    from predicate import generate_true

    pairs = ([value, value] for value in generate_true(value_p))
    yield from (pair for pair in pairs if not predicate(pair))


@generate_false.register(HasPathPredicate)
def generate_has_path(predicate: HasPathPredicate[Any]) -> Iterator[Any]:
    from predicate import generate_true

    yield {}

    path = predicate.path
    root_p = path[0]
    rest_path = path[1:]

    if rest_path:
        valid_keys = generate_true(root_p)
        false_rest_values: Iterator[Any] = generate_false(HasPathPredicate(path=rest_path))
        # zip ends the stream when a part has no values (e.g. nothing is false for always_true_p); a bare next() would
        # raise a RuntimeError in a generator (PEP 479)
        yield from ({key: value} for key, value in zip(valid_keys, false_rest_values, strict=False))
    else:
        yield from ({key: None} for key in generate_false(root_p))


@generate_false.register(GeLePredicate)
def generate_ge_le(predicate: GeLePredicate[Any]) -> Iterator[Any]:
    match lower := predicate.lower, upper := predicate.upper:
        case datetime(), _:
            yield from interleave(
                random_datetimes(upper=lower - timedelta(seconds=1)),
                random_datetimes(lower=upper + timedelta(seconds=1)),
            )
        case int(), _:
            yield from interleave(
                random_ints(lower=lower - 100, upper=lower - 1),
                random_ints(lower=upper + 1, upper=upper + 100),
            )
        case float(), _:
            yield from interleave(
                random_floats(lower=lower - 100.0, upper=lower - 0.01),
                random_floats(lower=upper + 0.01, upper=upper + 100.0),
            )
        case _:
            raise ValueError(f"Can't generate for type {type(lower)}")


@generate_false.register(GeLtPredicate)
def generate_ge_lt(predicate: GeLtPredicate[Any]) -> Iterator[Any]:
    match lower := predicate.lower, upper := predicate.upper:
        case datetime(), _:
            yield from interleave(
                random_datetimes(upper=lower - timedelta(seconds=1)),
                random_datetimes(lower=upper),
            )
        case int(), _:
            yield from interleave(
                random_ints(lower=lower - 100, upper=lower - 1),
                random_ints(lower=upper, upper=upper + 100),
            )
        case float(), _:
            yield from interleave(
                random_floats(lower=lower - 100.0, upper=lower - 0.01),
                random_floats(lower=upper, upper=upper + 100.0),
            )
        case _:
            raise ValueError(f"Can't generate for type {type(lower)}")


@generate_false.register(GtLePredicate)
def generate_gt_le(predicate: GtLePredicate[Any]) -> Iterator[Any]:
    match lower := predicate.lower, upper := predicate.upper:
        case datetime(), _:
            yield from interleave(
                random_datetimes(upper=lower),
                random_datetimes(lower=upper + timedelta(seconds=1)),
            )
        case int(), _:
            yield from interleave(
                random_ints(lower=lower - 100, upper=lower),
                random_ints(lower=upper + 1, upper=upper + 100),
            )
        case float(), _:
            yield from interleave(
                random_floats(lower=lower - 100.0, upper=lower),
                random_floats(lower=upper + 0.01, upper=upper + 100.0),
            )
        case _:
            raise ValueError(f"Can't generate for type {type(lower)}")


@generate_false.register(GtLtPredicate)
def generate_gt_lt(predicate: GtLtPredicate[Any]) -> Iterator[Any]:
    match lower := predicate.lower, upper := predicate.upper:
        case datetime(), _:
            yield from interleave(
                random_datetimes(upper=lower),
                random_datetimes(lower=upper),
            )
        case int(), _:
            yield from interleave(
                random_ints(lower=lower - 100, upper=lower),
                random_ints(lower=upper, upper=upper + 100),
            )
        case float(), _:
            yield from interleave(
                random_floats(lower=lower - 100.0, upper=lower),
                random_floats(lower=upper, upper=upper + 100.0),
            )
        case _:
            raise ValueError(f"Can't generate for type {type(lower)}")


@generate_false.register(DivisibleByPredicate)
@generate_false.register(CoprimeWithPredicate)
@generate_false.register(IsFactorOfPredicate)
def generate_divisibility(predicate: Predicate[int]) -> Iterator[Any]:
    yield from satisfying(random_ints(), lambda x: not predicate(x), FILTER_ATTEMPTS)


@generate_false.register(GePredicate)
def generate_ge(predicate: GePredicate[Any]) -> Iterator[Any]:
    match v := predicate.v:
        case datetime():
            yield from random_datetimes(upper=v - timedelta(seconds=1))
        case float():
            yield from random_floats(upper=v - sys.float_info.epsilon)
        case int():
            yield v - 1
            yield from random_ints(upper=v - 1)
        case str():
            yield from random_strings_lower(v)
        case UUID():
            yield from random_uuids_between(upper=v.int - 1)
        case _:
            raise ValueError(f"Can't generate for type {type(v)}")


@generate_false.register(GtPredicate)
def generate_gt(predicate: GtPredicate[Any]) -> Iterator[Any]:
    match v := predicate.v:
        case datetime():
            yield from random_datetimes(upper=v)
        case float():
            yield from random_floats(upper=v)
        case int():
            yield v
            yield from random_ints(upper=v)
        case str():
            yield v
            yield from random_strings_lower(v)
        case UUID():
            yield from random_uuids_between(upper=v.int)
        case _:
            raise ValueError(f"Can't generate for type {type(v)}")


@generate_false.register(IsFalsyPredicate)
def generate_falsy(_predicate: IsFalsyPredicate[Any]) -> Iterator[Any]:
    yield from generate_anys(IsTruthyPredicate())


@generate_false.register(CompPredicate)
def generate_comp_p(predicate: CompPredicate[Any, Any]) -> Iterator[Any]:
    # fn can't be inverted, so filter random values; inputs that make fn raise are skipped
    yield from satisfying(random_anys(), lambda value: evaluate_comp(predicate, value) is False, FILTER_ATTEMPTS)


@generate_false.register(FnPredicate)
def generate_fn_p(predicate: FnPredicate[Any]) -> Iterator[Any]:
    yield from predicate.generate_false_fn()


@generate_false.register(ContainsPredicate)
def generate_contains(predicate: ContainsPredicate) -> Iterator[str]:
    if predicate.substring:
        # Removing its first character guarantees that the substring cannot occur.
        first_character = predicate.substring[0]
        yield from (text.replace(first_character, "") for text in random_strings())


@generate_false.register(InPredicate)
def generate_in[T](predicate: InPredicate[T]) -> Iterator[T]:
    from predicate import generate_true

    yield from generate_true(NotInPredicate(v=predicate.v))


@generate_false.register(LePredicate)
def generate_le(predicate: LePredicate[Any]) -> Iterator[Any]:
    match v := predicate.v:
        case datetime():
            yield from random_datetimes(lower=predicate.v + timedelta(seconds=1))
        case float():
            yield from random_floats(lower=predicate.v + 0.01)
        case int():
            yield v + 1
            yield from random_ints(lower=predicate.v + 1)
        case str():
            yield from random_strings_greater(v)
        case UUID():
            yield from random_uuids_between(lower=v.int + 1)
        case _:
            raise ValueError(f"Can't generate for type {type(v)}")


@generate_false.register(LtPredicate)
def generate_lt(predicate: LtPredicate[Any]) -> Iterator[Any]:
    match v := predicate.v:
        case datetime():
            yield from random_datetimes(lower=v)
        case float():
            yield from random_floats(lower=v)
        case int():
            yield v
            yield from random_ints(lower=v)
        case str():
            yield v
            yield from random_strings_greater(v)
        case UUID():
            yield from random_uuids_between(lower=v.int)
        case _:
            raise ValueError(f"Can't generate for type {type(v)}")


@generate_false.register(NePredicate)
def generate_ne[T](predicate: NePredicate[T]) -> Iterator[T]:
    yield from repeat(predicate.v)


@generate_false.register(IsNonePredicate)
def generate_none(_predicate: IsNonePredicate[Any]) -> Iterator[Any]:
    yield from generate_anys(IsNotNonePredicate())


@generate_false.register(IsRegexPredicate)
def generate_is_regex(_predicate: IsRegexPredicate[Any]) -> Iterator[Any]:
    yield from cycle(["(", "[a-", "*", "a{2,1}", 42, None])


@generate_false.register(IsProtocolPredicate)
def generate_is_protocol(_predicate: IsProtocolPredicate[Any]) -> Iterator[Any]:
    yield from cycle([int, str, list, dict, object])


@generate_false.register(ImplementsProtocolPredicate)
def generate_implements_protocol(predicate: ImplementsProtocolPredicate[Any]) -> Iterator[Any]:
    from predicate import generate_true

    protocol = predicate.protocol
    valid = next(generate_true(predicate))
    attributes = {name: getattr(valid, name) for name in protocol_members(protocol)}

    def implementation(members: dict[str, Any]) -> type:
        return type(f"{protocol.__name__}Implementation", (), members)

    # Leave out one member at a time
    missing = [implementation({n: v for n, v in attributes.items() if n != name}) for name in attributes]
    # Give one method at a time the wrong signature
    wrong_signature = [
        implementation(attributes | {name: next(generate_false(same_signature_p(method)))})
        for name, method in getmembers(protocol, isfunction)
        if predicate.args_match and name in attributes
    ]

    yield from cycle(missing + wrong_signature)


@generate_false.register(SameSignaturePredicate)
def generate_same_signature(predicate: SameSignaturePredicate[Any]) -> Iterator[Any]:
    sig = signature(predicate.function, eval_str=True)
    parameters = list(sig.parameters.values())

    required = Parameter(unused_name(sig), Parameter.KEYWORD_ONLY)
    signatures = [with_parameters(sig, required)]
    if parameters:
        signatures.append(sig.replace(parameters=parameters[1:]))

    yield from cycle([*(function_with_signature(s) for s in signatures), None])


@generate_false.register(IsValidSpecPredicate)
def generate_is_valid_spec(predicate: IsValidSpecPredicate) -> Iterator[Any]:
    from predicate import generate_true
    from predicate.spec.annotation import param_predicate
    from predicate.spec.hints import resolved_signature

    sig = resolved_signature(predicate.function)
    valid: Spec = first(generate_true(predicate))
    args = valid["args"]

    def with_args(new_args: Mapping[str, Predicate[Any]]) -> Spec:
        return {**valid, "args": new_args}

    params = sig.parameters.values()
    candidates: list[Spec] = [
        with_args({**args, unused_name(sig): always_true_p}),  # parameter not in the signature
        *(with_args({k: v for k, v in args.items() if k != p.name}) for p in params),  # parameter left out
        {"args": args},  # no ret, as `valid` has one
        *(with_args({**args, p.name: ~param_predicate(p)}) for p in params),  # not implied by the annotation
    ]
    # Not every mutation is invalid, e.g. an annotated parameter may be left out
    yield from cycle([c for c in candidates if not predicate(c)])


@generate_false.register(NotPredicate)
def generate_not[T](predicate: NotPredicate[T]) -> Iterator[T]:
    from predicate import generate_true

    yield from generate_true(predicate.predicate)


@generate_false.register(NotInPredicate)
def generate_not_in[T](predicate: NotInPredicate[T]) -> Iterator[T]:
    from predicate import generate_true

    yield from generate_true(InPredicate(v=predicate.v))


@generate_false.register(IsNotNonePredicate)
def generate_not_none(_predicate: IsNotNonePredicate[Any]) -> Iterator[Any]:
    yield None


@generate_false.register(IsTruthyPredicate)
def generate_truthy(_predicate: IsTruthyPredicate[Any]) -> Iterator[Any]:
    yield from cycle((False, 0, (), "", {}))


@generate_false.register(IsInstancePredicate)
def generate_is_instance_p(predicate: IsInstancePredicate[Any]) -> Iterator[Any]:
    if predicate.instance_klass[0] is Hashable:
        yield from random_non_hashables()
        return
    not_predicate = NotPredicate(predicate=predicate)
    yield from generate_anys(not_predicate)


@generate_false.register(IsAsyncPredicate)
def generate_is_async_p(predicate: IsAsyncPredicate[Any]) -> Iterator[Any]:
    yield from random_lambdas()


@generate_false.register(IsNamedTuplePredicate)
def generate_is_named_tuple_p(predicate: IsNamedTuplePredicate[Any]) -> Iterator[Any]:
    # Plain tuples are the interesting near misses
    yield from interleave(random_tuples(), generate_anys(NotPredicate(predicate=predicate)))


@generate_false.register(IsLambdaPredicate)
def generate_is_lambda_p(predicate: IsLambdaPredicate[Any]) -> Iterator[Any]:
    if (nr_of_parameters := predicate.nr_of_parameters) is None:
        not_predicate = NotPredicate(predicate=predicate)
        yield from generate_anys(not_predicate)
    else:
        lower = 0
        upper = min(5, 2 * nr_of_parameters)
        nr_of_parameters_p = ge_le_p(lower=lower, upper=upper) & ne_p(nr_of_parameters)
        yield from random_lambdas(nr_of_parameters_p=nr_of_parameters_p)


def _attempt_n(producer: Predicate[Any], condition: Predicate[Any], n: int = 100) -> bool:
    _sentinel = object()
    candidate = next((item for item in take(n, generate_false(producer)) if not condition(item)), _sentinel)
    return candidate is not _sentinel


@generate_false.register(Implies)
def generate_implies[T](predicate: Implies[T]) -> Iterator[T]:
    from predicate import generate_true

    # p => q is false when p holds and q doesn't, i.e. when p & ~q holds
    yield from generate_true(predicate.left & ~predicate.right)


@generate_false.register(CompiledPredicate)
def generate_compiled(predicate: CompiledPredicate[Any], **kwargs: Any) -> Iterator[Any]:
    from predicate import generate_false

    yield from generate_false(predicate.predicate, **kwargs)


@generate_false.register(OrPredicate)
def generate_or[T](predicate: OrPredicate[T]) -> Iterator[T]:
    if optimize(predicate) == always_true_p:
        return

    left = predicate.left
    right = predicate.right

    found_left = _attempt_n(producer=left, condition=right)
    found_right = _attempt_n(producer=right, condition=left)

    iterables = []
    if found_left:
        iterables.append(satisfying(generate_false(left), lambda item: not right(item), FILTER_ATTEMPTS))
    if found_right:
        iterables.append(satisfying(generate_false(right), lambda item: not left(item), FILTER_ATTEMPTS))

    if not iterables:
        raise NoValuesFoundError(f"Couldn't generate values that satisfy {predicate}")

    yield from random_first_from_iterables(*iterables)


@generate_false.register
def generate_dict_of_p(dict_of_predicate: DictOfPredicate) -> Iterator[Any]:
    from predicate import generate_true

    key_value_predicates = dict_of_predicate.key_value_predicates
    length = len(key_value_predicates)
    if length == 0:
        # no key can match, so no dict is true
        keys = (take(random.randint(0, 3), random_hashables()) for _ in repeat(None))
        yield from (dict(zip(k, random_anys(), strict=False)) for k in keys)
        return
    max_number = 2**length - 1
    generators = [
        ((generate_false(key_p), generate_false(value_p)), (generate_true(key_p), generate_true(value_p)))
        for key_p, value_p in key_value_predicates
    ]

    while True:
        n = random.randint(1, max_number)
        values = take(length, bool_array_from_int(n))
        try:
            item = {
                next(key_gen): next(val_gen)
                for (false_gens, true_gens), use_true in zip(generators, values, strict=False)
                for key_gen, val_gen in [true_gens if use_true else false_gens]
            }
        except StopIteration:  # a key or value generator ran dry: nothing more to generate (PEP 479)
            return
        yield item


@generate_false.register
def generate_frozendict_of_p(frozendict_of_predicate: FrozenDictOfPredicate) -> Iterator[Any]:
    from predicate import generate_true

    dict_of_predicate = frozendict_of_predicate.dict_of_predicate
    if sys.version_info >= (3, 15):
        # interleave invalid frozendicts with dicts that would be valid, but aren't frozen
        yield from interleave_longest(
            (frozendict(d) for d in generate_dict_of_p(dict_of_predicate)),  # noqa: F821
            generate_true(dict_of_predicate),
        )
    elif dict_of_predicate.key_value_predicates:
        yield from generate_true(dict_of_predicate)
    else:
        yield from generate_dict_of_p(dict_of_predicate)  # not frozen, so false


@generate_false.register(ListOfPredicate)
def generate_list_of_p(
    list_of_predicate: ListOfPredicate[Any], *, length_p: Predicate[int] = default_at_least_one_length_p
) -> Iterator[Any]:
    predicate = list_of_predicate.predicate

    # No false item exists (e.g. always_true_p), so no iterable is false either (#388)
    if not take(1, generate_false(predicate)):
        return

    while True:
        yield list(_generate_at_least_one_false(predicate, length_p=length_p))


def bool_array_from_int(n: int) -> Iterable[bool]:
    while n:
        yield n % 2 == 0
        n >>= 1
    while True:
        yield True


_DRY = object()


@generate_false.register(TupleOfPredicate)
def generate_tuple_of_p(tuple_of_predicate: TupleOfPredicate[Any]) -> Iterator[Any]:
    from predicate import generate_true

    predicates = tuple_of_predicate.predicates

    length = len(predicates)
    if length == 0:
        # only () is true, so any non-empty tuple is false
        yield from (tuple(take(random.randint(1, 3), random_anys())) for _ in repeat(None))
        return

    max_number = 2**length - 1
    generators = [(generate_false(predicate), generate_true(predicate)) for predicate in predicates]

    while True:
        n = random.randint(1, max_number)
        values = take(length, (bool_array_from_int(n)))
        items = [next(generator[value], _DRY) for generator, value in zip(generators, values, strict=False)]
        if any(
            item is _DRY for item in items
        ):  # a sub-generator ran dry: end the stream instead of leaking StopIteration
            return
        yield tuple(items)


@generate_false.register(SetOfPredicate)
def generate_set_of_p(
    set_of_predicate: SetOfPredicate[Any], *, length_p: Predicate[int] = default_at_least_one_length_p
) -> Iterator[Any]:
    predicate = set_of_predicate.predicate

    results = (set(_generate_at_least_one_false(predicate, length_p=length_p)) for _ in repeat(None))
    # Filtering is needed because {False, 0} and {True, 1} result in {False} and {True}. It is bounded, so a predicate
    # without false values (e.g. always_true_p) ends the stream instead of searching forever
    yield from satisfying(results, ~set_of_predicate, attempts=100)


@generate_false.register(FrozenSetOfPredicate)
def generate_frozenset_of_p(
    frozenset_of_predicate: FrozenSetOfPredicate[Any], *, length_p: Predicate[int] = default_at_least_one_length_p
) -> Iterator[Any]:
    set_of_predicate: SetOfPredicate[Any] = SetOfPredicate[Any](frozenset_of_predicate.predicate)
    yield from (frozenset(s) for s in generate_set_of_p(set_of_predicate, length_p=length_p))


@generate_false.register(XorPredicate)
def generate_xor[T](predicate: XorPredicate[T]) -> Iterator[T]:
    if optimize(predicate) == always_true_p:
        yield from []
    else:
        from predicate.generator.generate_true import generate_true

        # Bounded, so a side without such a value ends its stream instead of searching forever
        attempts = 100
        not_right_and_not_left = satisfying(generate_false(predicate.right), ~predicate.left, attempts)
        if optimize(predicate.left & predicate.right) == always_false_p:
            yield from not_right_and_not_left

        left_and_right = satisfying(generate_true(predicate.left), predicate.right, attempts)

        yield from random_first_from_iterables(left_and_right, not_right_and_not_left)


def _generate_at_least_one_false(
    predicate: Predicate[Any], *, length_p: Predicate[int] = default_at_least_one_length_p
) -> tuple[Any]:
    from predicate import generate_true

    # The first int length, at least 1; also 1 when length_p has none (never true, or not ints). Short lists matter: a
    # false value late in a long list is not false for a match that only looks at the first items (exactly_n)
    # Bounded: a length_p that only gives other values (e.g. None) would be searched forever
    draws = take(100, values_or_nothing(generate_true(length_p)))
    length = max(next((n for n in draws if isinstance(n, int) and not isinstance(n, bool)), 1), 1)

    nr_false_values = random.randint(1, length) if length > 1 else 1
    nr_true_values = length - nr_false_values

    false_values = take(nr_false_values, generate_false(predicate))
    true_values = take(nr_true_values, generate_true(predicate))

    combined_values = false_values + true_values

    return random_permutation(combined_values)


@generate_false.register(JuxtPredicate)
def generate_juxt_p(predicate: JuxtPredicate[Any]) -> Iterator[Any]:
    yield from satisfying(random_anys(), lambda item: not predicate(item), FILTER_ATTEMPTS)


@generate_false.register(TeePredicate)
def generate_tee(_predicate: TeePredicate[Any]) -> Iterator[Any]:
    yield from []


@generate_false.register(MatchPredicate)
def generate_match_p(match_predicate: MatchPredicate[Any]) -> Iterator[Any]:
    predicates = match_predicate.predicates

    if (
        not predicates
    ):  # an empty pattern matches every iterable, unless the whole iterable has to match: then any item fails
        if match_predicate.full_match:
            yield from ([item] for item in random_anys())
        return

    predicate, *rest_predicates = predicates

    match predicate:
        case OptionalPredicate() | PlusPredicate() | StarPredicate() | ExactlyPredicate() | RepeatPredicate():
            yield from generate_false(predicate, predicates=rest_predicates)
        case Predicate():
            if rest_predicates:
                iter_first = generate_false(predicate)
                iter_rest: Iterator[Any] = generate_false(MatchPredicate(predicates=rest_predicates))
                # zip ends the stream when a part has no false values; a bare next() would raise (PEP 479)
                yield from (list(chain([first], rest)) for first, rest in zip(iter_first, iter_rest, strict=False))
            else:
                yield from zip(generate_false(predicate), strict=False)


@generate_false.register(ExactlyPredicate)
def generate_exactly_n(
    exactly_predicate: ExactlyPredicate[Any], *, predicates: Sequence[Predicate[Any]]
) -> Iterator[Any]:
    predicate = exactly_predicate.predicate

    list_of_predicate = is_list_of_p(predicate=predicate)

    n = exactly_predicate.n
    length_p = ne_p(n)

    if predicates:
        iter_first = generate_false(list_of_predicate, length_p=length_p)
        iter_rest: Iterator[Any] = generate_false(MatchPredicate(predicates=predicates))
        yield from (list(chain(first, rest)) for first, rest in zip(iter_first, iter_rest, strict=False))
    else:
        yield from generate_false(list_of_predicate, length_p=length_p)


@generate_false.register(CountPredicate)
def generate_count(count_predicate: CountPredicate[Any]) -> Iterator[Any]:
    from predicate import generate_true

    predicate = count_predicate.predicate
    length_p = count_predicate.length_p

    # Bounded: a length_p whose false values are all negative (e.g. ge_p(0)) has no invalid count and ends the stream
    invalid_counts = satisfying(generate_false(length_p), lambda c: c >= 0, FILTER_ATTEMPTS)

    for count in invalid_counts:
        true_values = take(count, generate_true(predicate))

        # lists and tuples keep duplicates, so the count is preserved (sets would not)
        make = random.choice((list, tuple))
        yield make(random_permutation(true_values))

        nr_false = random.randint(1, 5)
        if false_values := take(nr_false, generate_false(predicate)):
            yield make(random_permutation(true_values + false_values))


def _subclasses(klass: type) -> set[Any]:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        return set(type.__subclasses__(klass))  # klass.__subclasses__() is unbound for type itself


@generate_false.register(ImpliesPredicate)
def generate_implies_p(predicate: ImpliesPredicate[Any]) -> Iterator[Any]:
    # ponytail: implies is sound but incomplete, so these are predicates it can't prove to imply the other one
    yield from satisfying(random_predicates_like(predicate.predicate), lambda p: not predicate(p), FILTER_ATTEMPTS)


@generate_false.register(IsSamePredicate)
def generate_is_same(is_same_predicate: IsSamePredicate[Any]) -> Iterator[Any]:
    yield from repeat(~is_same_predicate.predicate)


@generate_false.register(IsSubclassPredicate)
def generate_is_subclass(is_subclass_predicate: IsSubclassPredicate[Any]) -> Iterator[Any]:
    all_sub_classes = _subclasses(object)

    match is_subclass_predicate.class_or_tuple:
        case tuple(klasses):
            target_klasses = list(klasses)
        case UnionType() as union_type:
            target_klasses = list(get_args(union_type))
        case _ as klass:
            target_klasses = [klass]

    subclasses = set(flatten(_subclasses(klass) for klass in target_klasses))
    if non_subclasses := all_sub_classes - subclasses:
        while True:
            yield from non_subclasses


@generate_false.register(IsPredicate)
def generate_is(is_predicate: IsPredicate[Any]) -> Iterator[Any]:
    singletons = (True, False, None, Ellipsis, (), NotImplemented)
    selection = [v for v in singletons if v is not is_predicate.v]

    yield from cycle(selection)


@generate_false.register(IsSubsetPredicate)
def generate_is_subset(predicate: IsSubsetPredicate[Any]) -> Iterator[Any]:
    yield from satisfying(random_sets(), lambda s: not predicate(s), FILTER_ATTEMPTS)


@generate_false.register(IsRealSubsetPredicate)
def generate_is_real_subset(predicate: IsRealSubsetPredicate[Any]) -> Iterator[Any]:
    yield predicate.v  # v is not a real subset of itself
    yield from satisfying(random_sets(), lambda s: not predicate(s), FILTER_ATTEMPTS)


@generate_false.register(IsSupersetPredicate)
def generate_is_superset(predicate: IsSupersetPredicate[Any]) -> Iterator[Any]:
    yield from satisfying(random_sets(), lambda s: not predicate(s), FILTER_ATTEMPTS)


@generate_false.register(IsRealSupersetPredicate)
def generate_is_real_superset(predicate: IsRealSupersetPredicate[Any]) -> Iterator[Any]:
    yield predicate.v  # v is not a real superset of itself
    yield from satisfying(random_sets(), lambda s: not predicate(s), FILTER_ATTEMPTS)


@generate_false.register(IntersectsPredicate)
def generate_is_intersects(predicate: IntersectsPredicate[Any]) -> Iterator[Any]:
    yield set()  # empty set is disjoint from anything
    yield from satisfying(random_sets(), lambda s: not predicate(s), FILTER_ATTEMPTS)


@generate_false.register(SetOperationPredicate)
def generate_set_operation(predicate: SetOperationPredicate[Any]) -> Iterator[Any]:
    candidates = set_operation_candidates(predicate.v, generate_false(predicate.predicate))
    yield from satisfying(candidates, lambda s: not predicate(s), FILTER_ATTEMPTS)


@generate_false.register(EqualsSetPredicate)
def generate_equals_set(predicate: EqualsSetPredicate[Any]) -> Iterator[Any]:
    yield from satisfying(random_sets_around(predicate.v), lambda s: not predicate(s), FILTER_ATTEMPTS)


@generate_false.register(MultisetSubsetPredicate)
def generate_multiset_subset(predicate: MultisetSubsetPredicate[Any]) -> Iterator[Any]:
    yield from satisfying(random_counters_around(predicate.v), lambda c: not predicate(c), FILTER_ATTEMPTS)


@generate_false.register(IsPartitionOfPredicate)
def generate_is_partition_of(predicate: IsPartitionOfPredicate[Any]) -> Iterator[Any]:
    yield from random_non_partitions(predicate.v)


@generate_false.register(ReducePredicate)
def generate_reduce_p(predicate: ReducePredicate[Any]) -> Iterator[Any]:
    yield from []


@generate_false.register(RegexPredicate)
def generate_regex(predicate: RegexPredicate[Any]) -> Iterator[Any]:
    candidates = (s for s in islice(random_strings(), 100) if not predicate(s))
    yield from candidates

    yield from (s for s in random_anys() if not predicate(s))


@generate_false.register(IsCallablePredicate)
def generate_is_callable(predicate: IsCallablePredicate[Any]) -> Iterator[Any]:
    yield from satisfying(random_anys(), lambda item: not predicate(item), FILTER_ATTEMPTS)


@generate_false.register(IsPartialPredicate)
def generate_is_partial(predicate: IsPartialPredicate[Any]) -> Iterator[Any]:
    yield from satisfying(random_anys(), lambda item: not predicate(item), FILTER_ATTEMPTS)


@generate_false.register(RecurPredicate)
def generate_recur(predicate: RecurPredicate[Any], *, length_p: Predicate[int] = default_length_p) -> Iterator[Any]:
    from predicate import generate_true
    from predicate.generator.generate_true import recur_values

    starts = generate_true(predicate.predicate_1)
    # Empty when predicate_1 can't be false (e.g. always_true_p)
    singles = ([x] for x in generate_false(predicate.predicate_1))

    yield from [] if predicate.empty else [[]]

    # Bounded, so a predicate without any false values (e.g. a predicate_n that is always true) ends the stream
    # instead of spinning forever
    for length in islice(random_lengths(length_p), 1000):
        # A valid chain, followed by an element that breaks predicate_n for the last pair
        chain_values = recur_values(predicate, max(length, 1), next(starts))
        broken = take(1, generate_false(predicate.predicate_n(chain_values[-1])))
        yield from [chain_values + broken] if broken else []
        yield from take(1, singles)


@generate_false.register(RaisesPredicate)
def generate_raises(predicate: RaisesPredicate) -> Iterator[Any]:
    yield from repeat(lambda: None)


def _false_struct_required_fields(predicate: StructPredicate[Any]) -> Iterator[Any]:
    required = predicate.required
    optional = predicate.optional

    dict_of_predicate = DictOfPredicate(key_value_predicates=list(required.items()))

    optional_generators = {key: generate_false(value_p) for key, value_p in optional.items()}
    yield from (d | sample_optional_fields(optional_generators) for d in generate_dict_of_p(dict_of_predicate))


def _false_struct_extra_key_dicts(predicate: StructPredicate[Any]) -> Iterator[Any]:
    from predicate import generate_true

    required = predicate.required
    optional = predicate.optional

    known_keys = set(required) | set(optional)

    required_true_generators = {key: generate_true(value_p) for key, value_p in required.items()}
    optional_true_generators = {key: generate_true(value_p) for key, value_p in optional.items()}
    for extra_key in (key for key in random_strings(length_p=default_at_least_one_length_p) if key not in known_keys):
        values = {key: take(1, generator) for key, generator in required_true_generators.items()}
        if not all(values.values()):  # a required field that is never true: no dict is false only for its extra key
            return
        required_fields = {key: value for key, [value] in values.items()}
        yield required_fields | sample_optional_fields(optional_true_generators) | {extra_key: None}


@generate_false.register(StructPredicate)
def generate_struct(predicate: StructPredicate[Any]) -> Iterator[Any]:
    required_fields = _false_struct_required_fields(predicate)
    extra_key_dicts = _false_struct_extra_key_dicts(predicate)

    yield from random_first_from_iterables(required_fields, extra_key_dicts)
