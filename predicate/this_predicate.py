import inspect
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from functools import cached_property
from types import FrameType
from typing import Any, override

from more_itertools import first_true

from predicate.predicate import Explanation, Predicate
from predicate.result import Error, Ok, Result, unwrap


@dataclass
class ThisPredicate[T](Predicate[T]):
    """A predicate class that lazily references another predicate."""

    @cached_property
    def this_predicate(self) -> Predicate[Any]:
        # the search starts here and walks up through __call__ or explain_failure to the enclosing predicate
        return unwrap(find_this_predicate(inspect.currentframe(), self))

    def __call__(self, x: T) -> bool:
        return self.this_predicate(x)

    def __repr__(self) -> str:
        return "this_p"

    @override
    def explain_failure(self, x: T) -> Explanation:
        return {"reason": self.this_predicate.explain(x)}


def frames(frame: FrameType | None) -> Iterator[FrameType]:
    """Yield the frame and all its callers, innermost first."""
    while frame:
        yield frame
        frame = frame.f_back


def find_in_locals(items: Iterable[tuple[str, Any]], predicate: Predicate[Any]) -> Predicate[Any] | None:
    """Return the first local predicate (other than `predicate` itself) that contains `predicate`."""

    def is_other_predicate(key: str, value: object) -> bool:
        return isinstance(value, Predicate) and value is not predicate and key != "self"

    other_predicates = (value for key, value in items if is_other_predicate(key, value))

    return first_true(other_predicates, pred=lambda other: predicate in other)


def find_this_predicate(frame: FrameType | None, predicate: Predicate[Any]) -> Result[Predicate[Any], LookupError]:
    """Search the frame and its callers for the predicate that contains `predicate`."""
    found = first_true(find_in_locals(f.f_locals.items(), predicate) for f in frames(frame))
    return Ok(found) if found else Error(LookupError("No predicate found that contains this_p"))
