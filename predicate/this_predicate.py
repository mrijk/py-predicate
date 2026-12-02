import inspect
from collections.abc import Iterable
from dataclasses import dataclass
from functools import cached_property
from types import FrameType
from typing import Any, override

from more_itertools import first_true

from predicate.predicate import Explanation, Predicate


@dataclass
class ThisPredicate[T](Predicate[T]):
    """A predicate class that lazily references another predicate."""

    @cached_property
    def this_predicate(self) -> Predicate[Any]:
        return find_this_predicate(self.frame, self)

    def __call__(self, x: T) -> bool:
        self.frame = inspect.currentframe()
        return self.this_predicate(x)

    def __repr__(self) -> str:
        return "this_p"

    @override
    def explain_failure(self, x: T) -> Explanation:
        return {"reason": self.this_predicate.explain(x)}


def find_in_locals(locals: Iterable[tuple[str, Any]], predicate: Predicate[Any]) -> Predicate[Any] | None:
    def is_other_predicate(key: str, value: Any) -> bool:
        return isinstance(value, Predicate) and value != predicate and key != "self"

    other_predicates = (value for key, value in locals if is_other_predicate(key, value))

    return first_true(other_predicates, pred=lambda other: predicate in other)


def find_this_predicate(frame: FrameType | None, predicate: Predicate[Any]) -> Predicate[Any]:
    if frame is None:
        raise LookupError("No predicate found that contains this_p")
    locals = frame.f_locals.items()
    if found := find_in_locals(locals, predicate):
        return found

    return find_this_predicate(frame.f_back, predicate)
