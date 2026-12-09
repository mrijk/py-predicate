"""Hypothesis integration: turn predicates into Hypothesis search strategies.

Requires the optional dependency: pip install py-predicate[hypothesis]
"""

import math
import sys
from collections.abc import Callable, Coroutine, Iterable, Iterator, Sequence
from contextlib import suppress
from functools import partial, reduce
from itertools import islice
from typing import Any

from hypothesis import given
from hypothesis import strategies as st
from hypothesis.strategies import SearchStrategy
from more_itertools import first

from predicate.all_predicate import AllPredicate
from predicate.always_false_predicate import AlwaysFalsePredicate
from predicate.always_true_predicate import AlwaysTruePredicate
from predicate.and_predicate import AndPredicate
from predicate.any_predicate import AnyPredicate
from predicate.dict_of_predicate import DictOfPredicate
from predicate.eq_predicate import EqPredicate
from predicate.fn_predicate import is_even_p, is_finite_p, is_inf_p, is_nan_p, is_normal_p, is_odd_p, is_subnormal_p
from predicate.frozendict_of_predicate import FrozenDictOfPredicate
from predicate.frozenset_of_predicate import FrozenSetOfPredicate
from predicate.generator.generate_true import generate_true
from predicate.has_length_predicate import HasLengthPredicate
from predicate.in_predicate import InPredicate
from predicate.integrations.hypothesis import numeric
from predicate.integrations.hypothesis.containers import (
    from_dict_of,
    from_frozendict_of,
    from_mapping_view,
    from_sized,
    from_sized_of,
)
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
from predicate.list_of_predicate import ListOfPredicate
from predicate.negate import negate
from predicate.not_predicate import NotPredicate
from predicate.or_predicate import OrPredicate
from predicate.predicate import Predicate
from predicate.set_of_predicate import SetOfPredicate
from predicate.tuple_of_predicate import TupleOfPredicate
from predicate.type_var_predicate import FreeTypeVarPredicate
from predicate.xor_predicate import XorPredicate


def from_predicate[T](predicate: Predicate[T]) -> SearchStrategy[T]:
    """Return a Hypothesis strategy that generates values satisfying the predicate.

    Numeric bounds are merged into a single native strategy; anything else is generated from the
    predicate's type and filtered, so the result is correct for every predicate that knows its type.
    """
    leaves = _leaves(predicate)
    constraints = [c for leaf in leaves for c in numeric.constraints(leaf)]
    # A plain isinstance leaf is the weakest base (is_str_p & starts_with_p("a") should start from the prefix), so last
    others = sorted(
        (leaf for leaf in leaves if not numeric.constraints(leaf)),
        key=lambda leaf: isinstance(leaf, IsInstancePredicate),
    )

    base, filters = (numeric.strategy(constraints), others) if constraints else _base(others)
    return reduce(lambda strategy, p: strategy.filter(p), filters, base)


def from_predicate_false[T](predicate: Predicate[T]) -> SearchStrategy[T]:
    """Return a Hypothesis strategy that generates values not satisfying the predicate."""
    return from_predicate(~predicate)


def _base(leaves: list[Predicate[Any]]) -> tuple[SearchStrategy[Any], list[Predicate[Any]]]:
    """Return the strategy of the first leaf that has one, and the other leaves to filter on."""
    klasses = [k for leaf in leaves if isinstance(leaf, IsInstancePredicate) for k in leaf.instance_klass]
    typed = (from_sized_of(leaf.length_p, klasses) for leaf in leaves if isinstance(leaf, HasLengthPredicate))
    if (sized := first((s for s in typed if s is not None), None)) is not None:
        return sized, leaves  # is_str_p & has_length_p(...): a list of the right length would fail the type
    if (found := first(_strategies(leaves), None)) is None:
        return _from_leaf(leaves[0]), leaves[1:]  # raises the TypeError that says why there is none
    index, strategy = found
    return strategy, leaves[:index] + leaves[index + 1 :]


def _strategies(leaves: Sequence[Predicate[Any]]) -> Iterator[tuple[int, SearchStrategy[Any]]]:
    for index, leaf in enumerate(leaves):
        with suppress(TypeError):
            yield index, _from_leaf(leaf)


def given_predicate(
    *args: Predicate[Any], **kwargs: Predicate[Any]
) -> Callable[[Callable[..., Coroutine[object, object, None] | None]], Callable[..., None]]:
    """Like hypothesis.given, but takes predicates instead of strategies."""
    return given(*(from_predicate(p) for p in args), **{k: from_predicate(p) for k, p in kwargs.items()})


def _leaves(predicate: Predicate[Any]) -> list[Predicate[Any]]:
    match predicate:
        case AndPredicate(left, right):
            return [*_leaves(left), *_leaves(right)]
        case _:
            return [predicate]


def _anything() -> SearchStrategy[object]:
    # NotImplemented is excluded: bool(NotImplemented) is deprecated, and a TypeError from Python 3.14
    return st.from_type(object).filter(lambda x: x is not NotImplemented)


def _falsy() -> SearchStrategy[object]:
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
            return from_dict_of(predicate, pairs, from_predicate)
        case FrozenDictOfPredicate(pairs):
            return from_frozendict_of(predicate, pairs, from_predicate)
        case _:
            return _from_specialised(predicate)


def _from_specialised(predicate: Predicate[Any]) -> SearchStrategy[Any]:
    """Strings, sets, recursion, lengths and keys have dedicated strategies; the rest is generated from its type."""
    candidates = (
        from_text,
        from_set,
        partial(from_recur, recurse=from_predicate),
        partial(from_sized, recurse=from_predicate),
        partial(from_mapping_view, recurse=from_predicate),
    )
    strategies = (strategy for from_ in candidates if (strategy := from_(predicate)) is not None)
    found = first(strategies, None)
    return found if found is not None else _from_type(predicate)


# ponytail: a fixed random pool, so no shrinking and it differs per run; only for predicates without a type
_POOL_SIZE = 20


def _from_type(predicate: Predicate[Any]) -> SearchStrategy[Any]:
    """Generate values of the predicate's type, and keep those that satisfy it."""
    try:
        return st.from_type(predicate.klass).filter(predicate)
    except NotImplementedError:
        return _from_generator(predicate).filter(predicate)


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
            return _from_type(predicate) if negated == predicate else from_predicate(negated)
