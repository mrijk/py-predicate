from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from fractions import Fraction
from functools import partial
from ipaddress import IPv4Address, IPv6Address
from typing import Any, ClassVar, Protocol, cast, final, overload, runtime_checkable
from uuid import UUID

from more_itertools import spy

type Explanation = dict[str, Any]


@dataclass
class Predicate[T](ABC):
    """An abstract class to represent a predicate."""

    # Python operator precedence, used by repr to add parentheses: | < ^ < & < ~ < atoms
    precedence: ClassVar[int] = 5

    @abstractmethod
    def __call__(self, *args: Any, **kwargs: Any) -> bool:
        raise NotImplementedError

    @overload
    def __and__(self, other: "Predicate[T]") -> "Predicate[T]": ...

    @overload
    def __and__(self, other: Callable[[T], bool]) -> "Predicate[T]": ...

    def __and__(self, other: "Predicate[T] | Callable[[T], bool]") -> "Predicate[T]":
        """Return the 'and' predicate."""
        from predicate.and_predicate import AndPredicate

        left = resolve_predicate(self)
        right = _as_predicate(other)

        return AndPredicate(left=left, right=right)

    @overload
    def __rand__(self, other: "Predicate[T]") -> "Predicate[T]": ...

    @overload
    def __rand__(self, other: Callable[[T], bool]) -> "Predicate[T]": ...

    def __rand__(self, other: "Predicate[T] | Callable[[T], bool]") -> "Predicate[T]":
        """Return the 'rand' predicate."""
        from predicate.and_predicate import AndPredicate

        left = _as_predicate(other)
        right = resolve_predicate(self)

        return AndPredicate(left=left, right=right)

    @overload
    def __or__(self, other: "Predicate[T]") -> "Predicate[T]": ...

    @overload
    def __or__(self, other: Callable[[T], bool]) -> "Predicate[T]": ...

    def __or__(self, other: "Predicate[T] | Callable[[T], bool]") -> "Predicate[T]":
        """Return the 'or' predicate."""
        from predicate.or_predicate import OrPredicate

        left = resolve_predicate(self)
        right = _as_predicate(other)

        return OrPredicate(left=left, right=right)

    @overload
    def __ror__(self, other: "Predicate[T]") -> "Predicate[T]": ...

    @overload
    def __ror__(self, other: Callable[[T], bool]) -> "Predicate[T]": ...

    def __ror__(self, other: "Predicate[T] | Callable[[T], bool]") -> "Predicate[T]":
        """Return the 'ror' predicate."""
        from predicate.or_predicate import OrPredicate

        left = _as_predicate(other)
        right = resolve_predicate(self)

        return OrPredicate(left=left, right=right)

    @overload
    def __xor__(self, other: "Predicate[T]") -> "Predicate[T]": ...

    @overload
    def __xor__(self, other: Callable[[T], bool]) -> "Predicate[T]": ...

    def __xor__(self, other: "Predicate[T] | Callable[[T], bool]") -> "Predicate[T]":
        """Return the 'xor' predicate."""
        from predicate.xor_predicate import XorPredicate

        left = resolve_predicate(self)
        right = _as_predicate(other)

        return XorPredicate(left=left, right=right)

    @overload
    def __rxor__(self, other: "Predicate[T]") -> "Predicate[T]": ...

    @overload
    def __rxor__(self, other: Callable[[T], bool]) -> "Predicate[T]": ...

    def __rxor__(self, other: "Predicate[T] | Callable[[T], bool]") -> "Predicate[T]":
        """Return the 'rxor' predicate."""
        from predicate.xor_predicate import XorPredicate

        left = _as_predicate(other)
        right = resolve_predicate(self)

        return XorPredicate(left=left, right=right)

    def __invert__(self) -> "Predicate[T]":
        """Return the 'negated' predicate."""
        from predicate.not_predicate import NotPredicate

        return NotPredicate(predicate=self)

    def __contains__(self, predicate: "Predicate[Any]") -> bool:
        """Return True if the predicate argument is part of this predicate, otherwise False."""
        from predicate.predicate_tree import walk

        return any(predicate == node for node in walk(self))

    @property
    def children(self) -> Iterator["Predicate[Any]"]:
        """Return the predicates directly contained in this predicate; none for a leaf."""
        return iter(())

    @property
    def count(self) -> int:
        """Returns number of operators in a predicate. Used for optimization."""
        return 0

    @property
    def klass(self) -> type:
        raise NotImplementedError

    @final
    def explain(self, x: T, *args: Any, **kwargs: Any) -> Explanation:
        """Return the result and, when false, the details of the failure."""
        return self._explain(x, *args, **kwargs)

    def _explain(self, x: T, *args: Any, **kwargs: Any) -> Explanation:
        """Build a complete explanation; override when evaluation must happen only once."""
        if self(x, *args, **kwargs):
            return {"result": True}
        return {
            "result": False,
        } | self.explain_failure(x, *args, **kwargs)

    def explain_failure(self, x: Any, /, *args: Any, **kwargs: Any) -> Explanation:
        raise NotImplementedError

    def consumes(self, iterable: Iterable[Any]) -> Iterator[int]:
        """Yield how many items from the start of the iterable this predicate can match, for match_p.

        By default, a predicate matches a single item; predicates over several items (all_p, any_p, ...) override it.
        """
        [item], _ = spy(iterable)
        yield 1 if self(item) else 0


def _as_predicate(candidate: object) -> Predicate[Any]:
    match candidate:
        case Predicate():
            return resolve_predicate(candidate)
        case _ if callable(candidate):
            from predicate.function_predicate import fn_p

            return fn_p(candidate)
        case _:
            return cast("Predicate[Any]", NotImplemented)


def repr_operand(predicate: Predicate[Any], precedence: int) -> str:
    """Return repr of predicate, parenthesized if it binds looser than precedence."""
    return f"({predicate!r})" if predicate.precedence < precedence else repr(predicate)


def resolve_predicate[T](predicate: Predicate[T]) -> Predicate[T]:
    from predicate.predicate_factory import PredicateFactory

    match predicate:
        case PredicateFactory() as factory:
            return factory.predicate
        case _:
            return predicate


type ConstrainedT[T: (int, str, float, datetime, date, Decimal, Fraction, UUID, IPv4Address, IPv6Address)] = T


@runtime_checkable
class SupportsComparison(Protocol):
    """A type that supports the ordering operators <, <=, > and >=."""

    def __lt__(self, other: Any, /) -> bool: ...

    def __le__(self, other: Any, /) -> bool: ...

    def __gt__(self, other: Any, /) -> bool: ...

    def __ge__(self, other: Any, /) -> bool: ...


def predicate_partial[T](
    func: Callable[[Predicate[T], Predicate[T]], Predicate[T]], /, *args: Any, **kwargs: Any
) -> Callable[[Predicate[T]], Predicate[T]]:
    return partial(func, *args, **kwargs)
