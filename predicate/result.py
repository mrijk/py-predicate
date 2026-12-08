from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from more_itertools import first

type Result[T, E] = Ok[T] | Error[E]


@dataclass(frozen=True, slots=True)
class Ok[T]:
    """Successful result holding a value."""

    value: T

    def map[U](self, f: Callable[[T], U]) -> "Ok[U]":
        """Transform the value."""
        return Ok(f(self.value))

    def map_error[E, F](self, f: Callable[[E], F]) -> "Ok[T]":
        """Pass the value through."""
        return self

    def and_then[U, E](self, f: Callable[[T], Result[U, E]]) -> Result[U, E]:
        """Chain: apply f to the value."""
        return f(self.value)


@dataclass(frozen=True, slots=True)
class Error[E]:
    """Failed result holding an error."""

    error: E

    def map(self, f: Callable[[Any], Any]) -> "Error[E]":
        """Pass the error through."""
        return self

    def map_error[F](self, f: Callable[[E], F]) -> "Error[F]":
        """Transform the error."""
        return Error(f(self.error))

    def and_then[U](self, f: Callable[[Any], Result[U, E]]) -> Result[U, E]:
        """Chain: pass the error through."""
        return self


def sequence[T, E](results: Iterable[Result[T, E]]) -> Result[list[T], E]:
    """Turn an iterable of results into a result of a list: the first Error, or all values."""
    collected = list(results)
    if error := first((r for r in collected if isinstance(r, Error)), None):
        return error
    return Ok([r.value for r in collected if isinstance(r, Ok)])


def collect[K, T, E](results: Mapping[K, Result[T, E]]) -> Result[dict[K, T], E]:
    """Turn a mapping of results into a result of a mapping: the first Error, or all values."""
    return sequence(results.values()).map(lambda values: dict(zip(results, values, strict=True)))


def unwrap[T, E: BaseException](result: Result[T, E]) -> T:
    """Return the value of an Ok, raise the error of an Error: the bridge to the raising API."""
    match result:
        case Ok(value):
            return value
        case Error(error):
            raise error
