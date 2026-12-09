from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from typing import Any, override

from more_itertools import first_true

from predicate.predicate import Explanation, Predicate


def _split[T](iterable: Iterable[T], n: int) -> tuple[list[T], list[T]]:
    items = list(iterable)
    return items[:n], items[n:]


@dataclass
class ExactlyPredicate[T](Predicate[T]):
    """Match exactly n instances of the given predicate."""

    n: int
    predicate: Predicate[T]

    def __call__(self, iterable: Iterable[Any], *, predicates: Sequence[Predicate[Any]], full_match: bool) -> bool:
        from predicate.match_predicate import match

        head, rest = _split(iterable, self.n)
        if len(head) < self.n or not all(self.predicate(item) for item in head):
            return False
        return match(rest, predicates=predicates, full_match=full_match) if predicates else True

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield self.predicate

    def __repr__(self) -> str:
        return f"exactly({self.n}, {self.predicate!r})"

    @override
    def explain_failure(
        self, iterable: Iterable[T], *, predicates: Sequence[Predicate[Any]], full_match: bool
    ) -> Explanation:
        from predicate.match_predicate import reason

        head, rest = _split(iterable, self.n)
        explanations = (self.predicate.explain(item) for item in head)
        if failed := first_true(explanations, pred=lambda explanation: not explanation["result"]):
            return failed
        if len(head) < self.n:
            return {"reason": f"Not enough items in iterable, expected {self.n}"}
        return reason(rest, predicates=predicates, full_match=full_match)


def exactly_n[T](n: int, predicate: Predicate[T]) -> ExactlyPredicate[T]:
    """Match exactly n instances of the given predicate."""
    return ExactlyPredicate(n=n, predicate=predicate)
