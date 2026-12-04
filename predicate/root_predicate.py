import inspect
from dataclasses import dataclass
from functools import cached_property
from types import FrameType
from typing import Any, override

from more_itertools import first_true

from predicate.predicate import Explanation, Predicate
from predicate.result import Error, Ok, Result, unwrap
from predicate.this_predicate import find_in_locals, frames


@dataclass
class RootPredicate[T](Predicate[T]):
    """A predicate class that lazily references the predicate it is part of.

    The root is the first predicate that contains root_p, found by walking up the call stack and scanning each frame's
    locals from last defined to first. It is looked up on first use and then cached.
    """

    @cached_property
    def root_predicate(self) -> Predicate[Any]:
        # the search starts here and walks up through __call__ or explain_failure to the enclosing predicate
        return unwrap(find_root_predicate(inspect.currentframe(), self))

    def __call__(self, x: T) -> bool:
        return self.root_predicate(x)

    def __repr__(self) -> str:
        return "root_p"

    @override
    def explain_failure(self, x: T) -> Explanation:
        return {"reason": self.root_predicate.explain(x)}


def find_root_predicate(start_frame: FrameType | None, predicate: Predicate[Any]) -> Result[Predicate[Any], ValueError]:
    found = first_true(find_in_locals(reversed(list(f.f_locals.items())), predicate) for f in frames(start_frame))
    return Ok(found) if found else Error(ValueError("Could not find 'root' predicate"))
