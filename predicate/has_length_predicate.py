from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from itertools import islice
from typing import Any, Final, override

from more_itertools import ilen

from predicate.eq_predicate import eq_p, zero_p
from predicate.gt_predicate import pos_p
from predicate.predicate import Explanation, Predicate


@dataclass
class HasLengthPredicate[T](Predicate[T]):
    """A predicate class that models the 'length' predicate."""

    length_p: Predicate[int]

    def __call__(self, iterable: Iterable[T]) -> bool:
        return self.length_p(ilen(iterable))

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield self.length_p

    def __repr__(self) -> str:
        return f"has_length_p({self.length_p!r})"

    @override
    def explain_failure(self, iterable: Iterable[T]) -> Explanation:
        return {"reason": f"Expected length {self.length_p!r}, actual: {ilen(iterable)}"}

    @override
    def consumes(self, iterable: Iterable[Any]) -> Iterator[int]:
        for end in range(ilen(iterable) + 1):
            rest = islice(iterable, 0, end)
            if self(rest):
                yield end


def has_length_p(length_p: Predicate[int]) -> Predicate[Iterable[Any]]:
    """Return True if length of iterable is equal to value, otherwise False."""
    return HasLengthPredicate(length_p=length_p)


is_empty_p: Final[Predicate[Iterable[Any]]] = has_length_p(zero_p)
"""Predicate that returns True if the iterable is empty, otherwise False."""

is_not_empty_p: Final[Predicate[Iterable[Any]]] = has_length_p(pos_p)
"""Predicate that returns True if the iterable is not empty, otherwise False."""

is_singleton_p: Final[Predicate[Iterable[Any]]] = has_length_p(eq_p(1))
"""Predicate that returns True if the iterable has exactly one element, otherwise False."""
