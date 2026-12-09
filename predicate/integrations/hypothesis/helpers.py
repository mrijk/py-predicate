from collections.abc import Callable, Iterable
from typing import Any

from hypothesis import strategies as st
from hypothesis.strategies import SearchStrategy

from predicate.predicate import Predicate

# from_predicate, passed down to the strategies that recurse into inner predicates (avoids a circular import)
type Recurse = Callable[[Predicate[Any]], SearchStrategy[Any]]


def sampled_from[T](values: Iterable[T]) -> SearchStrategy[T]:
    """Like st.sampled_from, but an empty collection generates nothing instead of raising.

    The values are ordered by repr: set order follows the hash, which is randomized per process for strings, and
    Hypothesis needs a stable order to replay and shrink (it shrinks towards the first value).
    """
    ordered = sorted(values, key=repr)
    return st.sampled_from(ordered) if ordered else st.nothing()


def satisfying[T](strategy: SearchStrategy[Any] | None, predicate: Predicate[T]) -> SearchStrategy[T] | None:
    """Return the strategy filtered on the predicate, or None if there is no strategy.

    Compare with `is None`, not truthiness: Hypothesis warns when a strategy is used as a bool.
    """
    return None if strategy is None else strategy.filter(predicate)
