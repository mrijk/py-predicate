import math
from dataclasses import dataclass
from typing import Annotated, override

from predicate.ne_predicate import ne_p
from predicate.predicate import Explanation, Predicate


@dataclass
class DivisibleByPredicate(Predicate[int]):
    """A predicate class that models divisibility: x % n == 0."""

    n: Annotated[int, ne_p(0)]

    def __post_init__(self) -> None:
        if self.n == 0:
            raise ValueError("divisible_by_p: n must not be zero")

    def __call__(self, x: int) -> bool:
        return x % self.n == 0

    def __repr__(self) -> str:
        return f"divisible_by_p({self.n!r})"

    @override
    @property
    def klass(self) -> type:
        return int

    @override
    def explain_failure(self, x: int) -> Explanation:
        return {"reason": f"{x} is not divisible by {self.n!r}"}


@dataclass
class CoprimeWithPredicate(Predicate[int]):
    """A predicate class that models coprimality: math.gcd(x, n) == 1."""

    n: int

    def __call__(self, x: int) -> bool:
        return math.gcd(x, self.n) == 1

    def __repr__(self) -> str:
        return f"coprime_with_p({self.n!r})"

    @override
    @property
    def klass(self) -> type:
        return int

    @override
    def explain_failure(self, x: int) -> Explanation:
        return {"reason": f"{x} is not coprime with {self.n!r}"}


@dataclass
class IsFactorOfPredicate(Predicate[int]):
    """A predicate class that models x being a factor of n: n % x == 0 (zero is never a factor)."""

    n: int

    def __call__(self, x: int) -> bool:
        return x != 0 and self.n % x == 0

    def __repr__(self) -> str:
        return f"is_factor_of_p({self.n!r})"

    @override
    @property
    def klass(self) -> type:
        return int

    @override
    def explain_failure(self, x: int) -> Explanation:
        return {"reason": f"{x} is not a factor of {self.n!r}"}


def divisible_by_p(n: Annotated[int, ne_p(0)]) -> DivisibleByPredicate:
    """Return True if the value is divisible by n, otherwise False."""
    return DivisibleByPredicate(n=n)


multiple_of_p = divisible_by_p
"""Alias of divisible_by_p."""


def coprime_with_p(n: int) -> CoprimeWithPredicate:
    """Return True if the value and n have no common divisor other than 1, otherwise False."""
    return CoprimeWithPredicate(n=n)


def is_factor_of_p(n: int) -> IsFactorOfPredicate:
    """Return True if the value is a (nonzero) factor of n, otherwise False."""
    return IsFactorOfPredicate(n=n)
