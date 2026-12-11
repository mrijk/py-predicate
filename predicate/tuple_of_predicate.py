from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, override

from more_itertools import first

from predicate.helpers import predicates_repr
from predicate.predicate import Explanation, Predicate


@dataclass
class TupleOfPredicate[T](Predicate[T]):
    """A predicate class that models the tuple_of predicate."""

    predicates: tuple[Predicate[Any], ...]

    def __call__(self, x: Any) -> bool:
        match x:
            case tuple(t):
                return len(t) == len(self.predicates) and all(p(v) for p, v in zip(self.predicates, t, strict=False))
            case _:
                return False

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield from self.predicates

    def __repr__(self) -> str:
        return f"is_tuple_of_p({predicates_repr(self.predicates)})"

    @override
    def explain_failure(self, x: Any) -> Explanation:
        match x:
            case tuple(t):
                if (actual_length := len(t)) != (expected_length := len(self.predicates)):
                    return {"reason": f"Incorrect tuple size, expected: {expected_length}, actual: {actual_length}"}

                index, fail_p, fail_v = first(
                    (i, p, v) for i, (p, v) in enumerate(zip(self.predicates, t, strict=False)) if not p(v)
                )
                return {"index": index, "value": fail_v} | fail_p.explain_failure(fail_v)
            case _:
                return {"reason": f"{x} is not an instance of a tuple"}


def is_tuple_of_p(*predicates: Predicate[Any]) -> Predicate[Any]:
    """Return True if value is a tuple, and for all elements in the tuple the predicate is True, otherwise False."""
    return TupleOfPredicate(predicates=predicates)
