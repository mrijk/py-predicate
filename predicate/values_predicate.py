from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Any, override

from predicate.predicate import Explanation, Predicate


@dataclass
class ValuesPredicate[T](Predicate[T]):
    """A predicate class that applies a predicate to the values of a mapping, e.g. values_p(all_p(is_int_p))."""

    predicate: Predicate[Any]

    @override
    def __call__(self, v: Mapping[Any, Any]) -> bool:
        return self.predicate(list(v.values()))

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield self.predicate

    @override
    def __repr__(self) -> str:
        return f"values_p({self.predicate!r})"

    @override
    def explain_failure(self, v: Mapping[Any, Any]) -> Explanation:
        return {"reason": f"Values {list(v.values())} do not satisfy {self.predicate!r}"}


def values_p[T](predicate: Predicate[Any]) -> ValuesPredicate[T]:
    """Return True if the values of a mapping, as a list, satisfy the predicate, otherwise False."""
    return ValuesPredicate(predicate=predicate)
