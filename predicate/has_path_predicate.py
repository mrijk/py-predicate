from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import Annotated, Any, override

from predicate.ge_predicate import ge_p
from predicate.has_length_predicate import has_length_p
from predicate.helpers import predicates_repr
from predicate.predicate import Explanation, Predicate


@dataclass
class HasPathPredicate[T](Predicate[T]):
    """A predicate class that models the 'length' predicate."""

    path: Annotated[list[Predicate[Any]], has_length_p(ge_p(1))]  # an empty path has nothing to look for

    def __call__(self, x: Any) -> bool:
        if isinstance(x, Mapping):
            return _match_dict(x, path=self.path)
        return False

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield from self.path

    def __repr__(self) -> str:
        return f"has_path_p({predicates_repr(self.path)})"

    @override
    def explain_failure(self, x: Any) -> Explanation:
        if not isinstance(x, Mapping):
            return {"reason": f"Value {x} is not a Mapping"}
        current = x
        for i, p in enumerate(self.path):
            if not isinstance(current, Mapping):
                return {"reason": f"Expected a Mapping at path position {i}, got {type(current).__name__}"}
            keys = [k for k in current if p(k)]
            if not keys:
                return {"reason": f"No key matching {p!r} found at path position {i}"}
            current = current[keys[0]]
        return {"reason": f"Mapping {x} didn't match path"}  # pragma: no cover


def _match_dict(x: Mapping[Any, Any], *, path: Sequence[Predicate[Any]]) -> bool:
    first_p, *rest = path
    found = (v for k, v in x.items() if first_p(k))
    return any(_match_rest(value, rest) for value in found)


def _match_rest(value: Any, rest_path: Sequence[Predicate[Any]]) -> bool:
    match (value, rest_path):
        case (_, [_, *_]) if isinstance(value, Mapping):
            return _match_dict(value, path=rest_path)
        case (list(l), [first_p, *rest]):
            return first_p(l) and any(_match_rest(v, rest) for v in l)
        case (_, [p]):
            return p(value)
        case (_, []):
            return True
        case _:
            return False


def has_path_p(*predicates: Predicate[Any]) -> Predicate[Any]:
    """Return True if value is a dict, and contains the path specified by the predicates, otherwise False."""
    return HasPathPredicate(list(predicates))
