"""Hypothesis integration: turn predicates into Hypothesis search strategies.

Requires the optional dependency: pip install py-predicate[hypothesis]
"""

import builtins
import math
import sys
from collections.abc import Callable, Hashable, Iterable, Iterator, Mapping, Sequence
from contextlib import suppress
from functools import reduce
from itertools import islice
from typing import Any, Literal

from hypothesis import given
from hypothesis import strategies as st
from hypothesis.strategies import SearchStrategy

from predicate.all_predicate import AllPredicate
from predicate.always_false_predicate import AlwaysFalsePredicate
from predicate.always_true_predicate import AlwaysTruePredicate
from predicate.and_predicate import AndPredicate
from predicate.any_predicate import AnyPredicate
from predicate.count_predicate import CountPredicate
from predicate.dict_of_predicate import DictOfPredicate
from predicate.eq_predicate import EqPredicate
from predicate.fn_predicate import is_even_p, is_finite_p, is_inf_p, is_nan_p, is_normal_p, is_odd_p, is_subnormal_p
from predicate.frozendict_of_predicate import FrozenDictOfPredicate
from predicate.frozenset_of_predicate import FrozenSetOfPredicate
from predicate.ge_predicate import GePredicate
from predicate.generator.generate_true import generate_true
from predicate.gt_predicate import GtPredicate
from predicate.has_key_predicate import HasKeyPredicate
from predicate.has_length_predicate import HasLengthPredicate
from predicate.in_predicate import InPredicate
from predicate.integrations.hypothesis.helpers import sampled_from
from predicate.integrations.hypothesis.recur import from_recur
from predicate.integrations.hypothesis.sets import from_set
from predicate.integrations.hypothesis.strings import from_text
from predicate.is_falsy_predicate import IsFalsyPredicate
from predicate.is_instance_predicate import IsInstancePredicate
from predicate.is_none_predicate import IsNonePredicate
from predicate.is_not_none_predicate import IsNotNonePredicate
from predicate.is_same_predicate import IsSamePredicate
from predicate.is_subclass_predicate import IsSubclassPredicate
from predicate.is_truthy_predicate import IsTruthyPredicate
from predicate.items_predicate import ItemsPredicate
from predicate.keys_predicate import KeysPredicate
from predicate.le_predicate import LePredicate
from predicate.list_of_predicate import ListOfPredicate
from predicate.lt_predicate import LtPredicate
from predicate.negate import negate
from predicate.not_predicate import NotPredicate
from predicate.or_predicate import OrPredicate
from predicate.predicate import Predicate
from predicate.range_predicate import GeLePredicate, GeLtPredicate, GtLePredicate, GtLtPredicate
from predicate.set_of_predicate import SetOfPredicate
from predicate.tuple_of_predicate import TupleOfPredicate
from predicate.type_var_predicate import FreeTypeVarPredicate
from predicate.values_predicate import ValuesPredicate
from predicate.xor_predicate import XorPredicate

type _Number = int | float
type _Constraint = tuple[Literal["lo", "hi"], _Number, bool]  # (side, value, exclusive)
type _Bounds = dict[str, tuple[_Number | None, bool]]


def from_predicate(predicate: Predicate[Any]) -> SearchStrategy[Any]:
    """Return a Hypothesis strategy that generates values satisfying the predicate.

    Numeric bounds are merged into a single native strategy; anything else is generated from the
    predicate's type and filtered, so the result is correct for every predicate that knows its type.
    """
    leaves = _leaves(predicate)
    constraints = [c for leaf in leaves for c in _constraints(leaf)]
    # A plain isinstance leaf is the weakest base (is_str_p & starts_with_p("a") should start from the prefix), so last
    others = sorted(
        (leaf for leaf in leaves if not _constraints(leaf)), key=lambda leaf: isinstance(leaf, IsInstancePredicate)
    )

    base, filters = (_numeric(constraints), others) if constraints else _base(others)
    return reduce(lambda strategy, p: strategy.filter(p), filters, base)


def from_predicate_false(predicate: Predicate[Any]) -> SearchStrategy[Any]:
    """Return a Hypothesis strategy that generates values not satisfying the predicate."""
    return from_predicate(~predicate)


def _base(leaves: list[Predicate[Any]]) -> tuple[SearchStrategy[Any], list[Predicate[Any]]]:
    """Return the strategy of the first leaf that has one, and the other leaves to filter on."""
    if (found := next(_strategies(leaves), None)) is None:
        return _from_leaf(leaves[0]), leaves[1:]  # raises the TypeError that says why there is none
    index, strategy = found
    return strategy, leaves[:index] + leaves[index + 1 :]


def _strategies(leaves: Sequence[Predicate[Any]]) -> Iterator[tuple[int, SearchStrategy[Any]]]:
    for index, leaf in enumerate(leaves):
        with suppress(TypeError):
            yield index, _from_leaf(leaf)


def given_predicate(
    *args: Predicate[Any], **kwargs: Predicate[Any]
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Like hypothesis.given, but takes predicates instead of strategies."""
    return given(*(from_predicate(p) for p in args), **{k: from_predicate(p) for k, p in kwargs.items()})


def _leaves(predicate: Predicate[Any]) -> list[Predicate[Any]]:
    match predicate:
        case AndPredicate(left, right):
            return [*_leaves(left), *_leaves(right)]
        case _:
            return [predicate]


def _anything() -> SearchStrategy[Any]:
    # NotImplemented is excluded: bool(NotImplemented) is deprecated, and a TypeError from Python 3.14
    return st.from_type(object).filter(lambda x: x is not NotImplemented)


def _falsy() -> SearchStrategy[Any]:
    empties = (st.none(), st.just(0), st.just(0.0), st.just(False), st.just(""), st.just(b""), st.just(()))
    return st.one_of(*empties, st.builds(list), st.builds(dict), st.builds(set))


# Parameterless predicates: a base strategy; the predicate itself is applied as a filter on top
_BASE: dict[type, Callable[[], SearchStrategy[Any]]] = {
    AlwaysTruePredicate: _anything,
    FreeTypeVarPredicate: _anything,  # the lookup is by exact type, so this subclass of AlwaysTruePredicate needs its own
    AlwaysFalsePredicate: st.nothing,
    IsNonePredicate: st.none,
    IsNotNonePredicate: _anything,
    IsTruthyPredicate: _anything,
    IsFalsyPredicate: _falsy,
}


def _subclasses(klass: type[Any]) -> Iterator[type[Any]]:
    yield klass
    for sub in klass.__subclasses__():
        yield from _subclasses(sub)


def _from_subclass(klass_or_tuple: Any) -> SearchStrategy[Any]:
    # ponytail: only the subclasses that are loaded now; a union type is not expanded
    klasses = klass_or_tuple if isinstance(klass_or_tuple, tuple) else (klass_or_tuple,)
    return sampled_from({sub for klass in klasses if isinstance(klass, type) for sub in _subclasses(klass)})


# The predefined fn_p predicates, by identity: a function can't be inspected, but these are known
_NAMED: dict[int, Callable[[], SearchStrategy[Any]]] = {
    id(is_even_p): lambda: st.integers().map(lambda n: 2 * n),
    id(is_odd_p): lambda: st.integers().map(lambda n: 2 * n + 1),
    id(is_finite_p): lambda: st.floats(allow_nan=False, allow_infinity=False),
    id(is_inf_p): lambda: st.sampled_from([-math.inf, math.inf]),
    id(is_nan_p): lambda: st.just(math.nan),
    id(is_normal_p): lambda: st.floats(allow_nan=False, allow_infinity=False, allow_subnormal=False),
    id(is_subnormal_p): lambda: st.floats(5e-324, sys.float_info.min, exclude_max=True).flatmap(
        lambda x: st.sampled_from([x, -x])
    ),
}


def _from_leaf(predicate: Predicate[Any]) -> SearchStrategy[Any]:
    match predicate:
        case EqPredicate(v):
            return st.just(v)
        case OrPredicate(left, right):
            return st.one_of(from_predicate(left), from_predicate(right))
        case NotPredicate(inner):
            return _from_not(predicate, inner)
        case IsInstancePredicate(klasses):
            return st.one_of(*(st.from_type(klass) for klass in klasses))
        case InPredicate(v) if isinstance(v, Iterable):
            return sampled_from(v)
        case IsSamePredicate(same):
            return st.just(same)
        case IsSubclassPredicate(klass_or_tuple):
            return _from_subclass(klass_or_tuple)
        case XorPredicate(left, right):
            return from_predicate(OrPredicate(AndPredicate(left, negate(right)), AndPredicate(negate(left), right)))
        case _:
            return _from_base(predicate)


def _from_base(predicate: Predicate[Any]) -> SearchStrategy[Any]:
    base = _BASE.get(type(predicate)) or _NAMED.get(id(predicate))
    return base().filter(predicate) if base else _from_collection(predicate)


def _from_collection(predicate: Predicate[Any]) -> SearchStrategy[Any]:
    match predicate:
        case AllPredicate(inner) | ListOfPredicate(inner):
            return st.lists(from_predicate(inner))
        case AnyPredicate(inner):
            # ponytail: every element matches; add non-matching filler elements if diversity matters
            return st.lists(from_predicate(inner), min_size=1)
        case SetOfPredicate(inner):
            return st.sets(from_predicate(inner))
        case FrozenSetOfPredicate(inner):
            return st.frozensets(from_predicate(inner))
        case TupleOfPredicate(predicates):
            return st.tuples(*(from_predicate(p) for p in predicates))
        case DictOfPredicate(pairs):
            return _from_dict_of(predicate, pairs)
        case FrozenDictOfPredicate(pairs):
            return _from_frozendict_of(predicate, pairs)
        case _:
            return _from_specialised(predicate)


def _from_specialised(predicate: Predicate[Any]) -> SearchStrategy[Any]:
    """Strings, sets, recursion, lengths and keys have dedicated strategies; anything else is generated from its type and filtered."""
    candidates = (from_text, from_set, from_recur, _from_sized, _from_mapping_view)
    strategies = (strategy for from_ in candidates if (strategy := from_(predicate)) is not None)
    found = next(strategies, None)
    return found if found is not None else _from_type(predicate).filter(predicate)


# ponytail: longer lengths aren't generated, raise it if a has_length_p needs them
_MAX_LENGTH = 100

_scalars: SearchStrategy[Any] = st.integers() | st.text() | st.none()


def _from_sized(predicate: Predicate[Any]) -> SearchStrategy[Any] | None:
    match predicate:
        case HasLengthPredicate(length_p):
            # sampled_from checks the whole range for a filter, so even a narrow length_p can't fail a health check
            lengths = st.sampled_from(range(_MAX_LENGTH + 1)).filter(length_p)
            return lengths.flatmap(lambda n: st.lists(st.integers(), min_size=n, max_size=n))
        case CountPredicate(inner, length_p):
            return _from_count(inner, length_p).filter(predicate)
        case HasKeyPredicate(key_p):
            return from_predicate(key_p).flatmap(_dicts_with_key).filter(predicate)
        case _:
            return None


def _from_mapping_view(predicate: Predicate[Any]) -> SearchStrategy[Any] | None:
    """Dicts built from what the inner predicate generates for their keys, values or items; verified afterwards."""
    match predicate:
        case KeysPredicate(inner):
            return from_predicate(inner).flatmap(_dicts_with_keys).filter(predicate)
        case ValuesPredicate(inner):
            return from_predicate(inner).flatmap(_dicts_with_values).filter(predicate)
        case ItemsPredicate(inner):
            return from_predicate(inner).map(_dict_of_pairs).filter(predicate)
        case _:
            return None


def _dicts_with_keys(keys: Any) -> SearchStrategy[dict[Any, Any]]:
    usable = isinstance(keys, Iterable) and all(isinstance(key, Hashable) for key in keys)
    return st.fixed_dictionaries(dict.fromkeys(keys, _scalars)) if usable else st.nothing()


def _dicts_with_values(values: Any) -> SearchStrategy[dict[Any, Any]]:
    return st.just(dict(enumerate(values))) if isinstance(values, Iterable) else st.nothing()


def _dict_of_pairs(items: Any) -> dict[Any, Any]:
    # Elements that aren't (key, value) pairs are dropped; the filter on the predicate rejects what that breaks
    pairs = items if isinstance(items, Iterable) else ()
    return {e[0]: e[1] for e in pairs if isinstance(e, tuple) and len(e) == 2 and isinstance(e[0], Hashable)}


# ponytail: counts above this aren't generated, raise it if a count_p needs them
_MAX_COUNT = 10


def _from_count(inner: Predicate[Any], length_p: Predicate[int]) -> SearchStrategy[list[Any]]:
    """Return a shuffled list with n elements matching inner, for an n that satisfies length_p, plus other elements."""
    counts = sampled_from(range(_MAX_COUNT + 1)).filter(length_p)
    fillers = st.lists(from_predicate(negate(inner)), max_size=_MAX_COUNT)
    matching = counts.flatmap(lambda n: st.lists(from_predicate(inner), min_size=n, max_size=n))
    return st.tuples(matching, fillers).flatmap(lambda parts: st.permutations([*parts[0], *parts[1]]))


def _dicts_with_key(key: Any) -> SearchStrategy[dict[Any, Any]]:
    # The other keys have the type of key: key_p is applied to every key, and may raise for another type
    others = st.dictionaries(st.from_type(type(key)), _scalars)
    return st.builds(_with_key, others, st.just(key), _scalars)


def _with_key(extra: Mapping[Any, Any], key: Any, value: Any) -> dict[Any, Any]:
    return {**extra, key: value}


def _from_dict_of(
    predicate: DictOfPredicate, pairs: Sequence[tuple[Predicate[Any], Predicate[Any]]]
) -> SearchStrategy[Any]:
    """Merge one small dict per (key, value) pair; the filter drops empty dicts and key/value clashes."""
    parts = [st.dictionaries(from_predicate(key_p), from_predicate(value_p)) for key_p, value_p in pairs]
    return st.tuples(*parts).map(lambda ds: {k: v for d in ds for k, v in d.items()}).filter(predicate)


def _from_frozendict_of(
    predicate: FrozenDictOfPredicate, pairs: Sequence[tuple[Predicate[Any], Predicate[Any]]]
) -> SearchStrategy[Any]:
    # frozendict is only a builtin from Python 3.15; before that is_frozendict_p is never true
    if (frozendict := getattr(builtins, "frozendict", None)) is None:
        return st.nothing()
    return _from_dict_of(predicate.dict_of_predicate, pairs).map(frozendict).filter(predicate)


# ponytail: a fixed random pool, so no shrinking and it differs per run; only for predicates without a type
_POOL_SIZE = 20


def _from_type(predicate: Predicate[Any]) -> SearchStrategy[Any]:
    try:
        return st.from_type(predicate.klass)
    except NotImplementedError:
        return _from_generator(predicate)


def _from_generator(predicate: Predicate[Any]) -> SearchStrategy[Any]:
    """Sample from the generate_true generator, for a predicate that knows no type."""
    try:
        return sampled_from(list(islice(generate_true(predicate), _POOL_SIZE)))
    except ValueError:  # no generator is registered for this predicate
        raise TypeError(f"Can't derive a strategy for {predicate!r}") from None


def _from_not(predicate: NotPredicate[Any], inner: Predicate[Any]) -> SearchStrategy[Any]:
    """Push the negation inwards where possible (De Morgan, negate), otherwise generate and filter."""
    match inner:
        case AndPredicate(left, right):
            return from_predicate(OrPredicate(negate(left), negate(right)))
        case OrPredicate(left, right):
            return from_predicate(AndPredicate(negate(left), negate(right)))
        case IsInstancePredicate():
            return _anything().filter(predicate)
        case AllPredicate(q):
            return from_predicate(AnyPredicate(negate(q)))
        case AnyPredicate(q):
            return from_predicate(AllPredicate(negate(q)))
        case _:
            negated = negate(inner)
            return _from_type(predicate).filter(predicate) if negated == predicate else from_predicate(negated)


def _constraints(predicate: Predicate[Any]) -> list[_Constraint]:
    """Return the numeric bounds a predicate expresses, or [] if it is not a numeric bound."""
    found: list[_Constraint]
    match predicate:
        case GePredicate(v):
            found = [("lo", v, False)]
        case GtPredicate(v):
            found = [("lo", v, True)]
        case LePredicate(v):
            found = [("hi", v, False)]
        case LtPredicate(v):
            found = [("hi", v, True)]
        case GeLePredicate(lower, upper):
            found = [("lo", lower, False), ("hi", upper, False)]
        case GeLtPredicate(lower, upper):
            found = [("lo", lower, False), ("hi", upper, True)]
        case GtLePredicate(lower, upper):
            found = [("lo", lower, True), ("hi", upper, False)]
        case GtLtPredicate(lower, upper):
            found = [("lo", lower, True), ("hi", upper, True)]
        case _:
            return []
    return found if all(isinstance(value, int | float) for _, value, _ in found) else []


def _tighten(bounds: _Bounds, constraint: _Constraint) -> _Bounds:
    side, v, exclusive = constraint
    current, _ = bounds[side]
    tighter = current is None or (v > current if side == "lo" else v < current) or (v == current and exclusive)
    return bounds | {side: (v, exclusive)} if tighter else bounds


def _numeric(constraints: Sequence[_Constraint]) -> SearchStrategy[int] | SearchStrategy[float]:
    initial: _Bounds = {"lo": (None, False), "hi": (None, False)}
    bounds = reduce(_tighten, constraints, initial)
    (lo, lo_x), (hi, hi_x) = bounds["lo"], bounds["hi"]
    match lo, hi:
        case (int() | None, int() | None):
            return _integers(lo, lo_x, hi, hi_x)
        case _:
            return _floats(lo, lo_x, hi, hi_x)


def _integers(lo: int | None, lo_x: bool, hi: int | None, hi_x: bool) -> SearchStrategy[int]:
    lo = None if lo is None else lo + lo_x
    hi = None if hi is None else hi - hi_x
    empty = lo is not None and hi is not None and lo > hi
    return st.nothing() if empty else st.integers(min_value=lo, max_value=hi)


def _floats(lo: _Number | None, lo_x: bool, hi: _Number | None, hi_x: bool) -> SearchStrategy[float]:
    empty = lo is not None and hi is not None and (lo > hi or (lo == hi and (lo_x or hi_x)))
    return st.nothing() if empty else st.floats(lo, hi, exclude_min=lo_x, exclude_max=hi_x, allow_nan=False)
