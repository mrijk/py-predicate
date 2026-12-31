from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, Protocol, get_origin, override

from predicate.implements_protocol_predicate import implements_protocol_p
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
        return _accepts(get_origin(x) or x, klass)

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
    if isinstance(klass, tuple):
        return any(_accepts(x, candidate) for candidate in klass)
    if klass in (Any, type(Any)):
        return True
    if x is bool and klass is int:
        return False
    origin = get_origin(klass) or klass
    try:
        return issubclass(x, origin)
    except TypeError:
        # As in is_instance_p, a protocol may require a structural check.
        if issubclass(origin, Protocol):
            return implements_protocol_p(origin)(x)
        raise


def accepts_p[T](predicate: Predicate[T]) -> AcceptsPredicate[T]:
    """Return True if the predicate accepts the type, otherwise False."""
    return AcceptsPredicate(predicate=predicate)
