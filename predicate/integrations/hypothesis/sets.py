"""Strategies for the set predicates: subset, superset, intersects, equals, multiset subset and partition."""

from collections import Counter
from collections.abc import Sequence
from collections.abc import Set as AbstractSet
from typing import Any

from hypothesis import strategies as st
from hypothesis.strategies import SearchStrategy

from predicate.integrations.hypothesis.helpers import sampled_from
from predicate.predicate import Predicate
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


def from_set(predicate: Predicate[Any]) -> SearchStrategy[Any] | None:
    """Return a strategy for a set predicate, or None if the predicate isn't one."""
    strategy: SearchStrategy[Any]
    match predicate:
        case IsSubsetPredicate(v):
            strategy = _subsets(v)
        case IsRealSubsetPredicate(v):
            strategy = _subsets(v) if v else st.nothing()
        case IsSupersetPredicate(v):
            strategy = _supersets(v, min_extra=0)
        case IsRealSupersetPredicate(v):
            strategy = _supersets(v, min_extra=1)
        case IntersectsPredicate(v):
            strategy = _intersecting(v) if v else st.nothing()
        case EqualsSetPredicate(v):
            strategy = st.just(v).map(set)
        case MultisetSubsetPredicate(v):
            strategy = _sub_multisets(v)
        case IsPartitionOfPredicate(v):
            strategy = _partitions(v)
        case _:
            return None
    return _satisfying(strategy, predicate)


def _satisfying(strategy: SearchStrategy[Any], predicate: Predicate[Any]) -> SearchStrategy[Any]:
    return strategy.filter(predicate)


def _subsets[T](v: AbstractSet[T]) -> SearchStrategy[set[T]]:
    return st.sets(sampled_from(v))


def _supersets[T](v: AbstractSet[T], min_extra: int) -> SearchStrategy[set[T]]:
    return st.sets(_elements(v), min_size=min_extra).map(lambda extra: set(v) | extra)


def _intersecting[T](v: AbstractSet[T]) -> SearchStrategy[set[T]]:
    return st.builds(set.union, st.sets(sampled_from(v), min_size=1), st.sets(_elements(v)))


def _sub_multisets[T](v: Counter[T]) -> SearchStrategy[list[T]]:
    items = sorted(v.items(), key=lambda item: repr(item[0]))  # stable order, see sampled_from
    counts = st.tuples(*(st.integers(0, max(n, 0)) for _, n in items))
    return counts.map(lambda ns: [element for (element, _), n in zip(items, ns, strict=True) for _ in range(n)])


def _partitions[T](v: AbstractSet[T]) -> SearchStrategy[list[frozenset[T]]]:
    """Shuffle v and cut it at random places: every cut-up of a permutation is a partition."""
    items = sorted(v, key=repr)
    cuts = st.lists(st.booleans(), min_size=max(len(items) - 1, 0), max_size=max(len(items) - 1, 0))
    return st.tuples(st.permutations(items), cuts).map(lambda args: _split(*args))


def _split[T](items: Sequence[T], cuts: Sequence[bool]) -> list[frozenset[T]]:
    """Split items into blocks; a True in cuts starts a new block at the next item."""
    blocks: list[list[T]] = [list(items[:1])] if items else []
    for item, cut in zip(items[1:], cuts, strict=True):
        blocks[-1:] = [blocks[-1], [item]] if cut else [[*blocks[-1], item]]
    return [frozenset(block) for block in blocks]


def _elements(v: AbstractSet[Any]) -> SearchStrategy[Any]:
    """Elements of the same type(s) as v, for the extra elements of a superset; any simple value if v is empty."""
    types = {type(element) for element in v}
    return st.one_of(*(st.from_type(klass) for klass in types)) if types else st.integers() | st.text()
