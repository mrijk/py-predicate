from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, override

from predicate.predicate import Explanation, Predicate


@dataclass
class InPredicatePredicate[T](Predicate[T]):
    """A predicate class that models the 'in predicate tree'  predicate."""

    predicate: Predicate[Any]

    def __call__(self, predicate: Predicate[Any]) -> bool:
        return predicate in self.predicate

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield self.predicate

    def __repr__(self) -> str:
        return f"in_predicate_p({self.predicate})"

    @override
    def explain_failure(self, predicate: Predicate[Any]) -> Explanation:
        return {"reason": f"{predicate} is not part of predicate {self.predicate}"}


def in_predicate_p(predicate: Predicate[Any]) -> InPredicatePredicate[Any]:
    return InPredicatePredicate(predicate)
