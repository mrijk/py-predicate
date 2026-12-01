from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, override

from predicate.named_predicate import to_named_predicate
from predicate.predicate import Explanation, Predicate
from predicate.truth_table import get_named_predicates, truth_table


@dataclass
class IsSamePredicate[T](Predicate[Predicate[T]]):
    """A predicate class that checks if two predicates are equivalent by comparing the truth tables."""

    predicate: Predicate[T]

    @override
    def __call__(self, predicate: Predicate[T]) -> bool:
        return _is_same(self.predicate, predicate)

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield self.predicate

    @override
    def __repr__(self) -> str:
        return f"is_same_p({self.predicate!r})"

    @override
    def explain_failure(self, predicate: Predicate[T]) -> Explanation:
        named_p1 = to_named_predicate(self.predicate)
        named_p2 = to_named_predicate(predicate)

        if get_named_predicates(named_p1) != get_named_predicates(named_p2):
            return {"reason": "Predicates are not equivalent."}

        differences = [
            {"values": values, "expected": expected, "actual": actual}
            for (values, expected), (_, actual) in zip(truth_table(named_p1), truth_table(named_p2), strict=True)
            if expected != actual
        ]
        return {"reason": "Predicates have different truth tables.", "differences": differences}


def _is_same(p1: Predicate[Any], p2: Predicate[Any]) -> bool:
    named_p1 = to_named_predicate(p1)
    named_p2 = to_named_predicate(p2)

    if get_named_predicates(named_p1) != get_named_predicates(named_p2):
        return False

    table1 = truth_table(named_p1)
    table2 = truth_table(named_p2)

    return list(table1) == list(table2)


def is_same_p[T](predicate: Predicate[T]) -> IsSamePredicate[T]:
    """Return True if the predicate is the same, otherwise False."""
    return IsSamePredicate(predicate=predicate)
