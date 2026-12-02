from collections.abc import Mapping
from dataclasses import dataclass

from more_itertools import first


@dataclass(frozen=True, slots=True)
class Ok[T]:
    """Successful result holding a value."""

    value: T


@dataclass(frozen=True, slots=True)
class Error[E]:
    """Failed result holding an error."""

    error: E


type Result[T, E] = Ok[T] | Error[E]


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
