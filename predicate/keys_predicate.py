from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Any, override

from predicate.predicate import Explanation, Predicate


@dataclass
class KeysPredicate[T](Predicate[T]):
    """A predicate class that applies a predicate to the keys of a mapping, e.g. keys_p(is_subset_p({"a"}))."""

    predicate: Predicate[Any]

    @override
    def __call__(self, v: Mapping[Any, Any]) -> bool:
        return self.predicate(v.keys())

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield self.predicate

    @override
    def __repr__(self) -> str:
        return f"keys_p({self.predicate!r})"

    @override
    def explain_failure(self, v: Mapping[Any, Any]) -> Explanation:
        return {"reason": f"Keys {list(v.keys())} do not satisfy {self.predicate!r}"}


def keys_p[T](predicate: Predicate[Any]) -> KeysPredicate[T]:
    """Return True if the keys of a mapping satisfy the predicate, otherwise False."""
    return KeysPredicate(predicate=predicate)
