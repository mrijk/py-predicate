from collections.abc import Iterator
from typing import Any

from predicate.predicate import Predicate


def walk(predicate: Predicate[Any]) -> Iterator[Predicate[Any]]:
    """Yield the predicate and all predicates below it, in pre-order."""
    yield predicate
    for child in predicate.children:
        yield from walk(child)
