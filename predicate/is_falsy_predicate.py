from dataclasses import dataclass
from typing import Any, Final, override

from predicate.predicate import Explanation, Predicate


@dataclass
class IsFalsyPredicate[T](Predicate[T]):
    """A predicate class that models the falsy (0, False, [], "", etc.) predicate."""

    def __call__(self, x: object) -> bool:
        return not bool(x)

    def __repr__(self) -> str:
        return "is_falsy_p"

    @override
    def explain_failure(self, x: object) -> Explanation:
        return {"reason": f"{x!r} is not a falsy value"}


is_falsy_p: Final[IsFalsyPredicate[Any]] = IsFalsyPredicate()
"""Returns True if the value is falsy, otherwise False."""
