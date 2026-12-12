from collections.abc import Callable, Mapping
from typing import Any, NotRequired, TypedDict

from predicate.predicate import Predicate
from predicate.result import Result


class SpecViolationError(Exception):
    """Raised when a function doesn't conform to its Spec."""


class InvalidSpecError(Exception):
    """Raised when a Spec itself is invalid, e.g. it doesn't match the function signature."""


class UnresolvedAnnotationWarning(UserWarning):
    """Issued when an annotation can't be evaluated at runtime and is treated as Any."""


Spec = TypedDict(
    "Spec",
    {
        "args": Mapping[str, Predicate[Any]],
        "ret": NotRequired[Predicate[Any]],
        "ret_name": NotRequired[str],
        "pre": NotRequired[Callable[..., bool]],
        "fn": NotRequired[Callable[..., bool]],
        "fn_p": NotRequired[Callable[..., Predicate[Any]]],
        "raises": NotRequired[type[Exception] | tuple[type[Exception], ...]],
        "snapshot": NotRequired[Mapping[str, Callable[[Any], object]]],
    },
)

type SpecResult = Result[Spec, InvalidSpecError]
type Arguments = Mapping[str, object]
"""Argument values by parameter name."""
type ExerciseItem = tuple[tuple[object, ...], object]
"""What exercise yields per call: the generated arguments and the result (or the expected exception)."""

EMPTY_SPEC: Spec = {"args": {}}
