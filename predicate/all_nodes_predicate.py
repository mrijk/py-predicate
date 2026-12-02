from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, override

from more_itertools import first

from predicate.predicate import Explanation, Predicate
from predicate.predicate_tree import walk


@dataclass
class AllNodesPredicate[T](Predicate[T]):
    """A predicate class that models the 'all nodes' predicate: every node of a predicate tree satisfies a predicate."""

    predicate: Predicate[Any]

    def __call__(self, x: Any) -> bool:
        match x:
            case Predicate():
                return all(self.predicate(node) for node in walk(x))
            case _:
                return False

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield self.predicate

    def __repr__(self) -> str:
        return f"all_nodes_p({self.predicate!r})"

    @override
    def explain_failure(self, x: Any) -> Explanation:
        match x:
            case Predicate():
                node = first(node for node in walk(x) if not self.predicate(node))
                return {"reason": f"Node {node!r} of {x!r} does not satisfy {self.predicate!r}"}
            case _:
                return {"reason": f"Value `{x}` is not a predicate"}


def all_nodes_p(predicate: Predicate[Any]) -> Predicate[Any]:
    """Return True if all nodes of a predicate tree satisfy the predicate, otherwise False."""
    return AllNodesPredicate(predicate=predicate)
