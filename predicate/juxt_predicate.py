from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from typing import Any, override

from predicate.helpers import predicates_repr
from predicate.predicate import Explanation, Predicate


@dataclass
class JuxtPredicate[T](Predicate[T]):
    """A predicate class that models the juxtaposition predicate."""

    predicates: tuple[Predicate[T], ...]
    evaluate: Predicate[Iterable[bool]]

    def __call__(self, x: T) -> bool:
        result = (predicate(x) for predicate in self.predicates)
        return self.evaluate(result)

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield from self.predicates
        yield self.evaluate

    def __repr__(self) -> str:
        return f"juxt_p({predicates_repr(self.predicates)})"

    @override
    def explain_failure(self, x: Any) -> Explanation:
        results = [predicate(x) for predicate in self.predicates]
        return {
            "results": results,
            "evaluate": self.evaluate.explain(results),
        }


def juxt_p(*predicates: Predicate[Any], evaluate: Predicate[Iterable[bool]]) -> Predicate[Any]:
    """Apply each predicate to the same value, then evaluate the boolean results with the evaluate predicate."""
    return JuxtPredicate(predicates=predicates, evaluate=evaluate)
