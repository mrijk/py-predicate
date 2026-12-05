from collections.abc import Iterator
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from typing import Any, ClassVar, override

from predicate.predicate import Explanation, Predicate


@dataclass
class SetOperationPredicate[T](Predicate[T]):
    """Base class: apply a set operation with v to the value (converted to a set) and test the result."""

    v: AbstractSet[Any]
    predicate: Predicate[Any]

    name: ClassVar[str]

    def apply(self, s: AbstractSet[Any]) -> AbstractSet[Any]:
        raise NotImplementedError

    @override
    def __call__(self, x: Any) -> bool:
        try:
            s = set(x)
        except TypeError:  # not iterable, or unhashable elements
            return False
        return self.predicate(self.apply(s))

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield self.predicate

    @override
    def __repr__(self) -> str:
        return f"{self.name}({self.v!r}, {self.predicate!r})"

    @override
    def explain_failure(self, x: Any) -> Explanation:
        try:
            s = set(x)
        except TypeError:
            return {"reason": f"{x!r} can't be converted to a set"}
        result = self.apply(s)
        return {"reason": self.predicate.explain(result), "value": result}


class IntersectionPredicate[T](SetOperationPredicate[T]):
    """Apply a predicate to the intersection of the value and v."""

    name = "intersection_p"

    def apply(self, s: AbstractSet[Any]) -> AbstractSet[Any]:
        return s & self.v


class UnionPredicate[T](SetOperationPredicate[T]):
    """Apply a predicate to the union of the value and v."""

    name = "union_p"

    def apply(self, s: AbstractSet[Any]) -> AbstractSet[Any]:
        return s | self.v


class DifferencePredicate[T](SetOperationPredicate[T]):
    """Apply a predicate to the elements of the value that are not in v."""

    name = "difference_p"

    def apply(self, s: AbstractSet[Any]) -> AbstractSet[Any]:
        return s - self.v


class SymmetricDifferencePredicate[T](SetOperationPredicate[T]):
    """Apply a predicate to the elements that are in either the value or v, but not in both."""

    name = "symmetric_difference_p"

    def apply(self, s: AbstractSet[Any]) -> AbstractSet[Any]:
        return s ^ self.v


def intersection_p[T](v: AbstractSet[Any], predicate: Predicate[Any]) -> IntersectionPredicate[T]:
    """Return True if the intersection of the value and v satisfies the predicate."""
    return IntersectionPredicate(v, predicate)


def union_p[T](v: AbstractSet[Any], predicate: Predicate[Any]) -> UnionPredicate[T]:
    """Return True if the union of the value and v satisfies the predicate."""
    return UnionPredicate(v, predicate)


def difference_p[T](v: AbstractSet[Any], predicate: Predicate[Any]) -> DifferencePredicate[T]:
    """Return True if the value minus v satisfies the predicate."""
    return DifferencePredicate(v, predicate)


def symmetric_difference_p[T](v: AbstractSet[Any], predicate: Predicate[Any]) -> SymmetricDifferencePredicate[T]:
    """Return True if the symmetric difference of the value and v satisfies the predicate."""
    return SymmetricDifferencePredicate(v, predicate)
