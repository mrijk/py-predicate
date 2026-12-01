from dataclasses import dataclass
from itertools import takewhile
from typing import Any, Iterable, Iterator, override

from more_itertools import ilen

from predicate.predicate import Explanation, Predicate, resolve_predicate


@dataclass
class AnyPredicate[T](Predicate[T]):
    """A predicate class that models the 'any' predicate."""

    predicate: Predicate[T]

    def __call__(self, iterable: Iterable[T]) -> bool:
        return any(self.predicate(x) for x in iterable)

    def __contains__(self, predicate: Predicate[T]) -> bool:
        return predicate in self.predicate

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield self.predicate

    def __repr__(self) -> str:
        return f"any_p({self.predicate!r})"

    @override
    @property
    def klass(self) -> type:
        return self.predicate.klass

    @override
    @property
    def count(self) -> int:
        return 1 + self.predicate.count

    @override
    def explain_failure(self, iterable: Iterable[T]) -> Explanation:
        failures = [
            {"index": index, "value": item} | self.predicate.explain_failure(item)
            for index, item in enumerate(iterable)
        ]
        return {"failures": failures}

    @override
    def consumes(self, iterable: Iterable[Any]) -> Iterator[int]:
        consumed = takewhile(~self.predicate, iterable)
        len_consumed = ilen(consumed)
        len_iterable = ilen(iterable)
        if len_consumed < len_iterable:
            yield from range(len_consumed, len_iterable + 1)
        else:
            yield 0


def any_p[T](predicate: Predicate[T]) -> AnyPredicate[T]:
    """Return True if the predicate holds for any item in the iterable, otherwise False."""
    return AnyPredicate(predicate=resolve_predicate(predicate))
