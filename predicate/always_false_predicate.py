from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from typing import Any, Final, override

from predicate.predicate import Explanation, Predicate


@dataclass
class AlwaysFalsePredicate(Predicate[Any]):
    """A predicate class that models the 'False' predicate."""

    def __call__(self, *args: Any, **kwargs: Any) -> bool:
        return False

    def __repr__(self) -> str:
        return "always_false_p"

    @override
    def explain_failure(self, *args: Any, **kwargs: Any) -> Explanation:
        return {"reason": "Always returns False"}

    @override
    def consumes(self, iterable: Iterable[Any]) -> Iterator[int]:
        yield 0

    @override
    @property
    def klass(self) -> type:
        return type(Any)


always_false_p: Final[AlwaysFalsePredicate] = AlwaysFalsePredicate()
"""Predicate that always evaluates to False."""

never_p = always_false_p
"""Synonym for always_false_p."""
