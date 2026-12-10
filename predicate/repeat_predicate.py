from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from itertools import islice, takewhile
from typing import Annotated, Any, override

from more_itertools import ilen

from predicate.exactly_predicate import exactly_n
from predicate.ge_predicate import ge_p
from predicate.predicate import Explanation, Predicate


@dataclass
class RepeatPredicate[T](Predicate[T]):
    """Match exactly m to n instances of the given predicate."""

    m: int
    n: int
    predicate: Predicate[T]

    def __post_init__(self) -> None:
        if not 0 <= self.m <= self.n:  # an empty range would silently never match
            raise ValueError(f"repeat needs 0 <= m <= n, got m={self.m} and n={self.n}")

    def __call__(self, iterable: Iterable[Any], *, predicates: Sequence[Predicate[Any]], full_match: bool) -> bool:
        # Every attempt reads the items, and an iterator can only be read once. When nothing follows and a partial
        # match is enough, only the first n items are looked at, so that is all that is read.
        items = list(iterable) if predicates or full_match else list(islice(iterable, self.n))
        # the most repetitions first, as before; any stops at the first that matches
        return any(
            exactly_n(n, self.predicate)(items, predicates=predicates, full_match=full_match)
            for n in range(self.n, self.m - 1, -1)
        )

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield self.predicate

    def __repr__(self) -> str:
        return f"repeat({self.m}, {self.n}, {self.predicate!r})"

    @override
    def explain_failure(
        self, iterable: Iterable[T], *, predicates: Sequence[Predicate[Any]], full_match: bool
    ) -> Explanation:
        from predicate.match_predicate import reason

        items = list(iterable)
        matching = ilen(takewhile(self.predicate, items))  # how many items from the start satisfy the predicate
        if matching < self.m:
            expected = f"Expected between {self.m} and {self.n} matches of predicate `{self.predicate!r}`"
            return {"reason": f"{expected}, found {matching}"}
        # Enough matches, so what follows failed: explain it for the most repetitions, the first count that is tried
        return reason(items[min(matching, self.n) :], predicates=predicates, full_match=full_match)


def repeat[T](m: Annotated[int, ge_p(0)], n: Annotated[int, ge_p(0)], predicate: Predicate[T]) -> RepeatPredicate[T]:
    """Match exactly m to n instances of the given predicate."""
    return RepeatPredicate(m=m, n=n, predicate=predicate)
