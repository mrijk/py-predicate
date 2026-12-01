from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, ClassVar, override

from predicate.predicate import Explanation, Predicate, repr_operand


@dataclass
class OrPredicate[T](Predicate[T]):
    """A predicate class that models the 'or' predicate.

    Attributes
    ----------
    left: Predicate[T]
        left predicate of the OrPredicate
    right: Predicate[T]
        right predicate of the OrPredicate

    """

    left: Predicate[T]
    right: Predicate[T]

    precedence: ClassVar[int] = 1

    def __call__(self, x: T) -> bool:
        return self.left(x) or self.right(x)

    def __eq__(self, other: object) -> bool:
        match other:
            case OrPredicate(left, right):
                return (left == self.left and right == self.right) or (right == self.left and left == self.right)
            case _:
                return False

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield self.left
        yield self.right

    def __repr__(self) -> str:
        return f"{repr_operand(self.left, 1)} | {repr_operand(self.right, 2)}"

    def __contains__(self, predicate: Predicate[T]) -> bool:
        return predicate == self or predicate in self.left or predicate in self.right

    @override
    @property
    def klass(self) -> type:
        left, right = self.left.klass, self.right.klass
        return left if left == right else Any

    @override
    @property
    def count(self) -> int:
        return 1 + self.left.count + self.right.count

    @override
    def explain_failure(self, x: T) -> Explanation:
        return {
            "left": self.left.explain(x),
            "right": self.right.explain(x),
        }


def or_p[T](left: Predicate[T], right: Predicate[T]) -> OrPredicate[T]:
    return OrPredicate(left=left, right=right)
