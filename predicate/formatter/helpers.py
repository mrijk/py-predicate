from collections.abc import Iterable, Iterator
from typing import Any

from predicate.helpers import join_as_str


def set_to_str(v: Iterable[object]) -> str:
    return f"{{{join_as_str(v)}}}"


def match_arguments(predicate: object) -> Iterator[Any]:
    """Yield what a class pattern such as AndPredicate(left, right) would bind."""
    names: tuple[str, ...] = getattr(type(predicate), "__match_args__", ())
    yield from (getattr(predicate, name) for name in names)
