from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from itertools import takewhile
from typing import Any, override

from more_itertools import first, ilen

from predicate.always_true_predicate import always_true_p
from predicate.predicate import Explanation, Predicate


@dataclass
class StarPredicate[T](Predicate[T]):
    """Match any instances of the given predicate."""

    predicate: Predicate[T]

    def __call__(self, iterable: Iterable[Any], *, predicates: Sequence[Predicate[Any]], full_match: bool) -> bool:
        from predicate.match_predicate import match

        items = list(iterable)
        leading = ilen(takewhile(self.predicate, items))  # the most repetitions possible
        if not predicates:
            return leading == len(items)  # nothing follows, so the star has to consume everything
        # The most repetitions first, backing off one at a time, like a regular expression
        return any(
            match(items[count:], predicates=predicates, full_match=full_match) for count in range(leading, -1, -1)
        )

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield self.predicate

    def __repr__(self) -> str:
        return f"star({self.predicate!r})"

    @override
    def explain_failure(
        self, iterable: Iterable[T], *, predicates: Sequence[Predicate[Any]], full_match: bool
    ) -> Explanation:
        from predicate.match_predicate import reason

        items = list(iterable)
        rest = items[ilen(takewhile(self.predicate, items)) :]
        if predicates:
            return reason(rest, predicates=predicates, full_match=full_match)
        # Nothing follows the star, so it has to consume everything: the first item that doesn't match is the failure
        return self.predicate.explain(first(rest))


def star[T](predicate: Predicate[T]) -> StarPredicate[T]:
    """Match any instances of the given predicate."""
    return StarPredicate(predicate=predicate)


wildcard = star(always_true_p)
