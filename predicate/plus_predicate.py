from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from typing import Any, override

from predicate.predicate import Explanation, Predicate


@dataclass
class PlusPredicate[T](Predicate[T]):
    """Match at least one instance of the given predicate."""

    predicate: Predicate[T]

    def __call__(self, iterable: Iterable[Any], *, predicates: Sequence[Predicate[Any]], full_match: bool) -> bool:
        from predicate import star

        if not iterable:
            return False

        item, *rest = iterable
        return self.predicate(item) and star(self.predicate)(rest, predicates=predicates, full_match=full_match)

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield self.predicate

    def __repr__(self) -> str:
        return f"plus({self.predicate!r})"

    @override
    def explain_failure(
        self, iterable: Iterable[T], *, predicates: Sequence[Predicate[Any]], full_match: bool
    ) -> Explanation:
        if not iterable:
            return {"reason": f"Iterable should have at least one element to match against {self.predicate!r}"}

        from predicate import star

        item, *rest = iterable
        if not self.predicate(item):
            return self.predicate.explain(item)

        return star(self.predicate).explain(rest, predicates=predicates, full_match=full_match)  # type: ignore[arg-type]


def plus[T](predicate: Predicate[T]) -> PlusPredicate[T]:
    """Match at least one instance of the given predicate."""
    return PlusPredicate(predicate=predicate)
