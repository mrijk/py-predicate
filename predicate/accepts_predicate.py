from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, get_origin, override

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
        # ponytail: a tuple (from is_instance_p, or the element class of all_p/any_p/set_of_p) accepts every type
        return isinstance(klass, tuple) or _accepts(x, klass)

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield self.predicate

    @override
    def __repr__(self) -> str:
        return f"accepts_p({self.predicate!r})"

    @override
    def explain_failure(self, x: type) -> Explanation:
        return {"reason": f"{self.predicate!r} does not accept type {getattr(x, '__name__', repr(x))}"}


def _accepts(x: type, klass: Any) -> bool:
    if klass in (Any, type(Any)):
        return True
    if x is bool and klass is int:
        return False
    return issubclass(x, get_origin(klass) or klass)  # a generic alias such as Predicate[int] can't be used directly


def accepts_p[T](predicate: Predicate[T]) -> AcceptsPredicate[T]:
    """Return True if the predicate accepts the type, otherwise False."""
    return AcceptsPredicate(predicate=predicate)
