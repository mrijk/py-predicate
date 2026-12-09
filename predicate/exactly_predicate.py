from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from itertools import islice
from typing import Annotated, Any, override

from more_itertools import first_true

from predicate.ge_predicate import ge_p
from predicate.predicate import Explanation, Predicate


@dataclass
class ExactlyPredicate[T](Predicate[T]):
    """Match exactly n instances of the given predicate."""

    n: int
    predicate: Predicate[T]

    def __post_init__(self) -> None:
        if self.n < 0:
            raise ValueError(f"exactly_n needs n >= 0, got {self.n}")

    def __call__(self, iterable: Iterable[Any], *, predicates: Sequence[Predicate[Any]], full_match: bool) -> bool:
        from predicate.match_predicate import match

        iterator = iter(iterable)
        head = list(islice(iterator, self.n))  # only the first n items are needed to check them
        if len(head) < self.n or not all(self.predicate(item) for item in head):
            return False
        # Predicates after this one read the rest more than once, so it has to be a list for them. Without any,
        # match is true for a partial match and, for a full match, only reads the rest to see that it is empty.
        rest = list(iterator) if predicates else iterator
        return match(rest, predicates=predicates, full_match=full_match)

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

        iterator = iter(iterable)
        head = list(islice(iterator, self.n))
        rest = list(iterator)
        explanations = (self.predicate.explain(item) for item in head)
        if failed := first_true(explanations, pred=lambda explanation: not explanation["result"]):
            return failed
        if len(head) < self.n:
            return {"reason": f"Not enough items in iterable, expected {self.n}"}
        return reason(rest, predicates=predicates, full_match=full_match)


def exactly_n[T](n: Annotated[int, ge_p(0)], predicate: Predicate[T]) -> ExactlyPredicate[T]:
    """Match exactly n instances of the given predicate."""
    return ExactlyPredicate(n=n, predicate=predicate)
