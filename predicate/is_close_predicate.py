import math
from dataclasses import dataclass, field
from typing import Annotated, Any, override

from predicate.ge_predicate import ge_p
from predicate.predicate import Explanation, Predicate


@dataclass
class IsClosePredicate[T](Predicate[T]):
    """A predicate class that models approximate float equality."""

    target: float
    rel_tol: Annotated[float, ge_p(0.0)] = field(default=1e-9)  # math.isclose rejects negative tolerances
    abs_tol: Annotated[float, ge_p(0.0)] = field(default=0.0)

    def __call__(self, x: float) -> bool:
        return math.isclose(x, self.target, rel_tol=self.rel_tol, abs_tol=self.abs_tol)

    @override
    @property
    def klass(self) -> type:
        return float

    def __repr__(self) -> str:
        return f"is_close_p({self.target!r}, rel_tol={self.rel_tol!r}, abs_tol={self.abs_tol!r})"

    @override
    def explain_failure(self, x: float) -> Explanation:
        return {"reason": f"{x} is not close to {self.target!r}"}


def is_close_p(
    target: float, *, rel_tol: Annotated[float, ge_p(0.0)] = 1e-9, abs_tol: Annotated[float, ge_p(0.0)] = 0.0
) -> IsClosePredicate[Any]:
    """Return True if the value is approximately equal to target, otherwise False."""
    return IsClosePredicate(target=target, rel_tol=rel_tol, abs_tol=abs_tol)
