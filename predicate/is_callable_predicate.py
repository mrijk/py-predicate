from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from typing import Any, override

from more_itertools import first_true

from predicate.eq_predicate import EqPredicate, eq_p
from predicate.predicate import Explanation, Predicate

_NO_RETURN_ANNOTATION = object()


def _type_name(t: object) -> str:
    return getattr(t, "__name__", repr(t))


def _as_predicate(type_or_predicate: Any) -> Predicate[Any]:
    """Return a predicate for the annotation: a type is shorthand for eq_p(type)."""
    return type_or_predicate if isinstance(type_or_predicate, Predicate) else eq_p(type_or_predicate)


def _describe(predicate: Predicate[Any]) -> str:
    match predicate:
        case EqPredicate(v):
            return _type_name(v)
        case _:
            return repr(predicate)


def _signature(c: Callable[..., Any]) -> tuple[tuple[Any, ...], Any]:
    """Return the annotated parameter types and return type; the return type is a unique marker if missing."""
    annotations = getattr(c, "__annotations__", {})  # builtins have none
    params = tuple(param for key, param in annotations.items() if key != "return")
    return params, annotations.get("return", _NO_RETURN_ANNOTATION)


@dataclass
class IsCallablePredicate[T](Predicate[T]):
    """A predicate class that models the is_callable predicate.

    The predicates are applied to the parameter annotations and to the return annotation of the callable.
    """

    params: tuple[Predicate[Any], ...]
    return_type: Predicate[Any]

    def __call__(self, x: Any) -> bool:
        match x:
            case c if callable(c):
                params, return_type = _signature(c)
                return (
                    len(params) == len(self.params)
                    and all(expected(actual) for expected, actual in zip(self.params, params, strict=True))
                    and self.return_type(return_type)
                )
            case _:
                return False

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield from self.params
        yield self.return_type

    def __repr__(self) -> str:
        params = ", ".join(map(_describe, self.params))
        return f"is_callable_p([{params}], {_describe(self.return_type)})"

    @override
    def explain_failure(self, x: Any) -> Explanation:
        match x:
            case c if callable(c):
                params, return_type = _signature(c)

                if not self.return_type(return_type):
                    return {"reason": f"Wrong return type: {return_type}"}

                if len(params) != len(self.params):
                    return {"reason": f"Got {len(params)} parameters, expected {len(self.params)}"}
                combined = zip(self.params, params, strict=True)
                expected, actual = first_true(combined, pred=lambda pair: not pair[0](pair[1]))  # type: ignore[misc]

                return {"reason": f"Got type {_type_name(actual)}, expected {_describe(expected)}"}
            case _:
                return {"reason": f"{x} is not a Callable"}


def is_callable_p(params: Sequence[Any], return_type: Any) -> IsCallablePredicate[Any]:
    """Match a callable by its annotations: each parameter and the return type is a type or a predicate."""
    return IsCallablePredicate(tuple(map(_as_predicate, params)), _as_predicate(return_type))
