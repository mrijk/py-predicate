from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, TypeGuard, override

from predicate.helpers import all_true, first_false
from predicate.predicate import Explanation, Predicate


@dataclass
class SetOfPredicate[T](Predicate[T]):
    """A predicate class that models the set_of predicate."""

    predicate: Predicate[Any]

    def __call__(self, x: Any) -> TypeGuard[set[T]]:
        match x:
            case set() as s:
                return all_true(s, self.predicate)
            case _:
                return False

    def __contains__(self, predicate: Predicate[T]) -> bool:
        return predicate == self or predicate in self.predicate

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield self.predicate

    def __repr__(self) -> str:
        return f"is_set_of_p({self.predicate})"

    @property
    def klass(self) -> type:
        return self.predicate.klass

    @override
    def explain_failure(self, x: set[T]) -> Explanation:
        match x:
            case set() as s:
                fail = first_false(s, self.predicate)
                return {"reason": f"Item '{fail}' didn't match predicate {self.predicate}"}
            case _:
                return {"reason": f"{x} is not an instance of a set"}


def is_set_of_p[T](predicate: Predicate[T]) -> "SetOfPredicate[T]":
    """Return True if value is a set, and for all elements in the set the predicate is True, otherwise False."""
    return SetOfPredicate(predicate)
