from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from typing import Any, override

from predicate.predicate import Explanation, Predicate


@dataclass
class OptionalPredicate[T](Predicate[T]):
    """Match 0 or 1 instances of the given predicate."""

    predicate: Predicate[T]

    def __call__(self, iterable: Iterable[Any], *, predicates: Sequence[Predicate[Any]], full_match: bool) -> bool:
        from predicate.match_predicate import match

        items = list(iterable)
        if not items:
            # Nothing to match here, but what follows may still need an item
            return match(items, predicates=predicates, full_match=full_match)
        item, *rest = items
        if predicates:
            return (self.predicate(item) and match(rest, predicates=predicates, full_match=full_match)) or match(
                items, predicates=predicates, full_match=full_match
            )
        return self.predicate(item)

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield self.predicate

    def __repr__(self) -> str:
        return f"optional({self.predicate!r})"

    @override
    def explain_failure(
        self, iterable: Iterable[T], *, predicates: Sequence[Predicate[Any]], full_match: bool
    ) -> Explanation:
        from predicate.match_predicate import match, reason

        items = list(iterable)
        if not items:
            return reason(items, predicates=predicates, full_match=full_match)
        item, *rest = items

        if predicates:
            if not self.predicate(item):
                return reason(items, predicates=predicates, full_match=full_match)
            if not match(rest, predicates=predicates, full_match=full_match):
                return reason(rest, predicates=predicates, full_match=full_match)

        return self.predicate.explain_failure(item)


def optional[T](predicate: Predicate[T]) -> OptionalPredicate[T]:
    """Match 0 or 1 instances of the given predicate."""
    return OptionalPredicate(predicate=predicate)
