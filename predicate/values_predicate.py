from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Any, override

from predicate.all_predicate import all_p
from predicate.any_predicate import any_p
from predicate.predicate import Explanation, Predicate
from predicate.unique_predicate import unique_p


@dataclass
class ValuesPredicate[T](Predicate[T]):
    """A predicate class that applies a predicate to the values of a mapping, e.g. values_p(all_p(is_int_p))."""

    predicate: Predicate[Any]

    @override
    def __call__(self, v: Any) -> bool:
        return isinstance(v, Mapping) and self.predicate(list(v.values()))

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield self.predicate

    @override
    def __repr__(self) -> str:
        return f"values_p({self.predicate!r})"

    @override
    def explain_failure(self, v: Any) -> Explanation:
        if not isinstance(v, Mapping):
            return {"reason": f"{v} is not an instance of a Mapping"}
        return {"reason": f"Values {list(v.values())} do not satisfy {self.predicate!r}"}


def values_p[T](predicate: Predicate[Any]) -> ValuesPredicate[T]:
    """Return True if the values of a mapping, as a list, satisfy the predicate, otherwise False."""
    return ValuesPredicate(predicate=predicate)


def has_value_p(predicate: Predicate[Any]) -> ValuesPredicate[Any]:
    """Return True if at least one value of the mapping satisfies the predicate."""
    return values_p(any_p(predicate))


def all_values_p(predicate: Predicate[Any]) -> ValuesPredicate[Any]:
    """Return True if every value of the mapping satisfies the predicate."""
    return values_p(all_p(predicate))


def has_unique_values_p() -> ValuesPredicate[Any]:
    """Return True if the mapping has no duplicate values."""
    return values_p(unique_p)
