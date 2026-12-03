from dataclasses import dataclass
from typing import Any, Final, override

from predicate.predicate import Explanation, Predicate


@dataclass
class IsTruthyPredicate[T](Predicate[T]):
    """A predicate class that models the truthy (13, True, [1], "foo", etc.) predicate."""

    def __call__(self, x: object) -> bool:
        return bool(x)

    def __repr__(self) -> str:
        return "is_truthy_p"

    @override
    def explain_failure(self, x: object) -> Explanation:
        return {"reason": f"{x!r} is not a truthy value"}


is_truthy_p: Final[IsTruthyPredicate[Any]] = IsTruthyPredicate()
"""Returns True if the value is truthy, otherwise False."""
