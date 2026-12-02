from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from more_itertools import first

type Result[T, E] = Ok[T] | Error[E]


@dataclass(frozen=True, slots=True)
class Ok[T]:
    """Successful result holding a value."""

    value: T

    def and_then[U, E](self, f: Callable[[T], Result[U, E]]) -> Result[U, E]:
        """Chain: apply f to the value."""
        return f(self.value)


@dataclass(frozen=True, slots=True)
class Error[E]:
    """Failed result holding an error."""

    error: E

    def and_then[U](self, f: Callable[[Any], Result[U, E]]) -> Result[U, E]:
        """Chain: pass the error through."""
        return self


def collect[K, T, E](results: Mapping[K, Result[T, E]]) -> Result[dict[K, T], E]:
    """Turn a mapping of results into a result of a mapping: the first Error, or all values."""
    if error := first((r for r in results.values() if isinstance(r, Error)), None):
        return error
    return Ok({key: r.value for key, r in results.items() if isinstance(r, Ok)})


def unwrap[T, E: BaseException](result: Result[T, E]) -> T:
    """Return the value of an Ok, raise the error of an Error: the bridge to the raising API."""
    match result:
        case Ok(value):
            return value
        case Error(error):
            raise error
