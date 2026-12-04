from collections import Counter
from collections.abc import Iterable, Mapping
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from typing import Any, override

from predicate.predicate import Explanation, Predicate


@dataclass
class IsSubsetPredicate[T](Predicate[T]):
    """A predicate class that models the 'subset' predicate."""

    v: AbstractSet[T]

    def __call__(self, v: AbstractSet[T]) -> bool:
        return v <= self.v

    def __repr__(self) -> str:
        return f"is_subset_p({self.v})"

    @override
    def explain_failure(self, v: AbstractSet[T]) -> Explanation:
        return {"reason": f"{v} is not a subset of {self.v}"}


@dataclass
class IsRealSubsetPredicate[T](Predicate[T]):
    """A predicate class that models the 'real subset' predicate."""

    v: AbstractSet[T]

    def __call__(self, v: AbstractSet[T]) -> bool:
        return v < self.v

    def __repr__(self) -> str:
        return f"is_real_subset_p({self.v})"

    @override
    def explain_failure(self, v: AbstractSet[T]) -> Explanation:
        return {"reason": f"{v} is not a real subset of {self.v}"}


@dataclass
class IsSupersetPredicate[T](Predicate[T]):
    """A predicate class that models the 'superset' predicate."""

    v: AbstractSet[T]

    def __call__(self, v: AbstractSet[T]) -> bool:
        return v >= self.v

    def __repr__(self) -> str:
        return f"is_superset_p({self.v})"

    @override
    def explain_failure(self, v: AbstractSet[T]) -> Explanation:
        return {"reason": f"{v} is not a superset of {self.v}"}


@dataclass
class IsRealSupersetPredicate[T](Predicate[T]):
    """A predicate class that models the 'real superset' predicate."""

    v: AbstractSet[T]

    def __call__(self, v: AbstractSet[T]) -> bool:
        return v > self.v

    def __repr__(self) -> str:
        return f"is_real_superset_p({self.v})"

    @override
    def explain_failure(self, v: AbstractSet[T]) -> Explanation:
        return {"reason": f"{v} is not a real superset of {self.v}"}


@dataclass
class IntersectsPredicate[T](Predicate[T]):
    """A predicate class that returns True if the value shares at least one element with a given set."""

    v: AbstractSet[T]

    def __call__(self, v: AbstractSet[T]) -> bool:
        return not self.v.isdisjoint(v)

    def __repr__(self) -> str:
        return f"intersects_p({self.v})"

    @override
    def explain_failure(self, v: AbstractSet[T]) -> Explanation:
        return {"reason": f"{v} does not intersect with {self.v}"}


@dataclass
class EqualsSetPredicate[T](Predicate[T]):
    """A predicate class that returns True if the value, as a set, equals a given set."""

    v: AbstractSet[T]

    def __call__(self, v: Iterable[T]) -> bool:
        try:
            return set(v) == self.v
        except TypeError:  # not iterable, or unhashable elements
            return False

    def __repr__(self) -> str:
        return f"equals_set_p({self.v})"

    @override
    def explain_failure(self, v: Iterable[T]) -> Explanation:
        return {"reason": f"{v} is not equal to {self.v} as a set"}


@dataclass
class MultisetSubsetPredicate[T](Predicate[T]):
    """A predicate class that returns True if the value, as a multiset, is contained in a given multiset."""

    v: Counter[T]

    def __call__(self, v: Iterable[T]) -> bool:
        try:
            return Counter(v) <= self.v
        except TypeError:  # not iterable, or unhashable elements
            return False

    def __repr__(self) -> str:
        return f"multiset_subset_p({self.v})"

    @override
    def explain_failure(self, v: Iterable[T]) -> Explanation:
        return {"reason": f"{v} is not a sub-multiset of {self.v}"}


@dataclass
class IsPartitionOfPredicate[T](Predicate[T]):
    """A predicate class that returns True if the value is a collection of non-empty, disjoint sets covering v."""

    v: AbstractSet[T]

    def __call__(self, v: Iterable[AbstractSet[T]]) -> bool:
        return self._problem(v) is None

    def _problem(self, v: Any) -> str | None:
        try:
            blocks = list(v)
        except TypeError:
            return f"{v} is not a collection"
        if not all(isinstance(block, AbstractSet) for block in blocks):
            return f"{v} is not a collection of sets"
        union = set().union(*blocks)
        if not all(blocks):
            return f"{v} contains an empty set"
        if sum(map(len, blocks)) != len(union):
            return f"the sets in {v} are not disjoint"
        if union != self.v:
            return f"the union of {v} is not equal to {self.v}"
        return None

    def __repr__(self) -> str:
        return f"is_partition_of_p({self.v})"

    @override
    def explain_failure(self, v: Any) -> Explanation:
        return {"reason": self._problem(v) or f"{v} is a partition of {self.v}"}


def intersects_p[T](v: AbstractSet[T]) -> IntersectsPredicate[T]:
    """Return True if the value shares at least one element with v, otherwise False."""
    return IntersectsPredicate(v)


def is_subset_p[T](v: AbstractSet[T]) -> IsSubsetPredicate[T]:
    """Return True if the value is a subset, otherwise False."""
    return IsSubsetPredicate(v)


def is_real_subset_p[T](v: AbstractSet[T]) -> IsRealSubsetPredicate[T]:
    """Return True if the value is a real subset, otherwise False."""
    return IsRealSubsetPredicate(v)


def is_superset_p[T](v: AbstractSet[T]) -> IsSupersetPredicate[T]:
    """Return True if the value is a superset, otherwise False."""
    return IsSupersetPredicate(v)


def is_real_superset_p[T](v: AbstractSet[T]) -> IsRealSupersetPredicate[T]:
    """Return True if the value is a real superset, otherwise False."""
    return IsRealSupersetPredicate(v)


def equals_set_p[T](v: AbstractSet[T]) -> EqualsSetPredicate[T]:
    """Return True if the value, as a set, equals v. Unlike eq_p(v) this also accepts lists, tuples, etc."""
    return EqualsSetPredicate(v)


def multiset_subset_p[T](v: Iterable[T] | Mapping[T, int]) -> MultisetSubsetPredicate[T]:
    """Return True if the value, as a multiset, is contained in v: no element occurs more often than in v."""
    return MultisetSubsetPredicate(Counter(v))


def is_partition_of_p[T](v: AbstractSet[T]) -> IsPartitionOfPredicate[T]:
    """Return True if the value is a collection of non-empty, pairwise disjoint sets whose union equals v."""
    return IsPartitionOfPredicate(v)


is_proper_subset_p = is_real_subset_p
"""Alias of is_real_subset_p, using the standard mathematical name."""

is_proper_superset_p = is_real_superset_p
"""Alias of is_real_superset_p, using the standard mathematical name."""
