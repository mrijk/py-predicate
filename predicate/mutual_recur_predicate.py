from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from itertools import pairwise
from typing import Any, override

from more_itertools import spy

from predicate import always_true_p
from predicate.predicate import Explanation, Predicate

type MutualPredicateN[T] = Callable[[T], tuple[Any, ...]]
"""Called with an element: returns the predicate for the next element and the recursive predicate to continue with."""


@dataclass
class MutualRecurPredicate[T](Predicate[T]):
    """A predicate class that models the 'mutually recursive' predicate."""

    empty: bool
    predicate_1: Predicate[T]
    predicate_n: MutualPredicateN[T]

    def __call__(self, iterable: Iterable[T]) -> bool:
        head, _ = spy(iterable, 2)

        match head:
            case []:
                return self.empty
            case [x]:
                return self.predicate_1(x)
            case _:
                predicate_n = self.predicate_n
                for a, b in pairwise(iterable):
                    predicate, recur_predicate = predicate_n(a)
                    if not predicate(b):
                        return False
                    predicate_n = recur_predicate.predicate_n
                return True

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield self.predicate_1

    @override
    def explain_failure(self, iterable: Iterable[T]) -> Explanation:
        items = list(iterable)

        match items:
            case []:
                return {"reason": "Empty iterable is not allowed"}
            case [x]:
                return {"reason": self.predicate_1.explain(x)}
            case _:
                predicate_n = self.predicate_n
                for a, b in pairwise(items):
                    predicate, recur_predicate = predicate_n(a)
                    if not predicate(b):
                        return {"reason": predicate.explain(b), "pair": (a, b)}
                    predicate_n = recur_predicate.predicate_n
                return {}  # shouldn't reach here


def mutual_recur_p[T](
    predicate_n: MutualPredicateN[T],
    empty: bool = True,
    predicate_1: Predicate[T] = always_true_p,
) -> Predicate[T]:
    """Return True if the mutually recursive evaluated predicate is True, otherwise False."""
    return MutualRecurPredicate(empty=empty, predicate_1=predicate_1, predicate_n=predicate_n)
