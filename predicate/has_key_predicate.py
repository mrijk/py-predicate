from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Any, override

from predicate.predicate import Explanation, Predicate


@dataclass
class HasKeyPredicate[T](Predicate[T]):
    """A predicate class that models the has key."""

    key_p: Predicate[T]

    def __call__(self, v: Mapping[Any, Any]) -> bool:
        return any(self.key_p(k) for k in v)

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield self.key_p

    def __repr__(self) -> str:
        return f"has_key_p({self.key_p!r})"

    @override
    def explain_failure(self, v: Mapping[Any, Any]) -> Explanation:
        return {"reason": f"No key satisfying {self.key_p!r} found in {v}"}


def has_key_p[T](key_p: Predicate[T]) -> HasKeyPredicate[Any]:
    """Return True if dict contains a key satisfying key_p, otherwise False."""
    return HasKeyPredicate(key_p=key_p)
