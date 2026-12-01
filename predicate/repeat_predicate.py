from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, Iterable, override

from predicate.predicate import Explanation, Predicate


@dataclass
class RepeatPredicate[T](Predicate[T]):
    """Match exactly m to n instances of the given predicate."""

    m: int
    n: int
    predicate: Predicate[Any]

    def __call__(self, iterable: Iterable[Any], *, predicates: list[Predicate[Any]], full_match: bool) -> bool:
        from predicate import exactly_n

        for n in range(self.n, self.m - 1, -1):
            f = exactly_n(n, self.predicate)
            if f(iterable, predicates=predicates, full_match=full_match):
                return True
        return False

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield self.predicate

    def __repr__(self) -> str:
        return f"repeat({self.m}, {self.n}, {self.predicate!r})"

    @override
    def explain_failure(
        self, iterable: Iterable[T], *, predicates: list[Predicate[Any]], full_match: bool
    ) -> Explanation:
        return {"reason": f"Expected between {self.m} and {self.n} matches of predicate `{self.predicate!r}`"}


def repeat(m: int, n: int, predicate: Predicate[Any]) -> Predicate[Any]:
    """Match exactly m to n instances of the given predicate."""
    return RepeatPredicate(m=m, n=n, predicate=predicate)
