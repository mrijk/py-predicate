from collections.abc import Callable, Iterable, Mapping, Sequence
from functools import partial
from itertools import filterfalse
from typing import Any

from more_itertools import first

from predicate.predicate import Predicate


def callable_name(f: Callable[..., Any]) -> str:
    """Return a name for any callable, e.g. for a partial or an instance of a class with __call__ (#362)."""
    if isinstance(f, partial):
        return callable_name(f.func)
    return getattr(f, "__name__", type(f).__name__)


def all_true[T](iterable: Iterable[T], predicate: Predicate[T]) -> bool:
    return all(predicate(item) for item in iterable)


def first_false[T](iterable: Iterable[T], predicate: Predicate[T]) -> T | None:
    return first(filterfalse(predicate, iterable), default=None)


def predicates_repr(predicates: Iterable[Predicate[Any]]) -> str:
    return ", ".join(repr(predicate) for predicate in predicates)


def dict_predicates_repr(predicates: Mapping[str, Predicate[Any]]) -> str:
    items = ", ".join(f'"{k}": {v!r}' for k, v in predicates.items())
    return "{" + items + "}"


def key_value_pairs_repr(
    pairs: Iterable[tuple[Predicate[Any] | str, Predicate[Any]]], from_key: Callable[[Any], str] = repr
) -> str:
    return ", ".join(f"({from_key(k)}, {v!r})" for k, v in pairs)


def join_as_str(v: Iterable[object]) -> str:
    return ", ".join(str(item) for item in v)


def join_with_or(s: Sequence[str]) -> str:
    if len(s) < 2:
        return "".join(s)
    return f"{', '.join(s[:-1])} or {s[-1]}"


def fn_name(fn: Callable[..., Any]) -> str:
    """Return the name of a callable, falling back to its repr (e.g. for a lambda-less callable object)."""
    return getattr(fn, "__name__", repr(fn))
