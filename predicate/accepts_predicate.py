from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, override

from predicate.predicate import Explanation, Predicate


@dataclass
class AcceptsPredicate[T](Predicate[type]):
    """A predicate class that models the 'accept type' predicate."""

    predicate: Predicate[T]

    @override
    def __call__(self, x: type) -> bool:
        try:
            klass = self.predicate.klass
        except NotImplementedError:
            return True
        if klass in (Any, type(Any)):
            return True
        if isinstance(klass, tuple):
            return True
        if x is bool and klass is int:
            return False
        return issubclass(x, klass)

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield self.predicate

    @override
    def __repr__(self) -> str:
        return f"accepts_p({self.predicate!r})"

    @override
    def explain_failure(self, x: type) -> Explanation:
        return {"reason": f"{self.predicate!r} does not accept type {x.__name__}"}


def accepts_p[T](predicate: Predicate[T]) -> AcceptsPredicate[T]:
    """Return True if the predicate accepts the type, otherwise False."""
    return AcceptsPredicate(predicate=predicate)
