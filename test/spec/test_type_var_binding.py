from collections.abc import Callable
from typing import TypeVar

import pytest

from predicate import instrument_function
from predicate.spec.spec import SpecViolationError

T = TypeVar("T")
K = TypeVar("K")
V = TypeVar("V")


def dup(x: T) -> T:
    return x


def bad_dup(x: T) -> T:
    return str(x)  # type: ignore[return-value]


def first(xs: list[T]) -> T:
    return xs[0]


def bad_first(xs: list[T]) -> T:
    return 1  # type: ignore[return-value]


def widen(a: T, b: T) -> T:
    return b


def bad_many(a: T, b: T, c: T, d: T, e: T) -> T:
    return None  # type: ignore[return-value]


def first_value(d: dict[K, V]) -> V:
    return next(iter(d.values()))


def bad_first_value(d: dict[K, V]) -> V:
    return "x"  # type: ignore[return-value]


def same_or_callable(x: T) -> T | Callable[[T], int]:
    return len


def bad_same_or_callable(x: T) -> T | Callable[[T], int]:
    return "text"  # type: ignore[return-value]


def maybe(x: T) -> T | None:
    return None


def test_ok():
    assert instrument_function(dup, {"args": {}})(1) == 1
    assert instrument_function(first, {"args": {}})(["a"]) == "a"
    assert instrument_function(widen, {"args": {}})(1, "a") == "a"
    assert instrument_function(maybe, {"args": {}})(1) is None


def test_violation():
    with pytest.raises(SpecViolationError, match="T=int"):
        instrument_function(bad_dup, {"args": {}})(1)
    with pytest.raises(SpecViolationError, match="T=str"):
        instrument_function(bad_first, {"args": {}})(["a"])


def test_violation_lists_the_bound_types_in_a_fixed_order():
    # A set of classes has no fixed order (a class hashes by address), so the message sorts the names
    with pytest.raises(SpecViolationError, match=r"T=bool\|bytes\|float\|int\|str\)"):
        instrument_function(bad_many, {"args": {}})(1, "a", 1.5, True, b"x")


def test_callable_arm_with_a_type_variable_is_still_checked():
    # The T inside Callable[[T], int] is no binding site, so that arm is checked as a plain callable, not waved through
    assert instrument_function(same_or_callable, {"args": {}})(1) is len
    with pytest.raises(SpecViolationError, match="T=int"):
        instrument_function(bad_same_or_callable, {"args": {}})(1)


def test_dict_binds_keys_and_values():
    assert instrument_function(first_value, {"args": {}})({"a": 1}) == 1
    with pytest.raises(SpecViolationError, match=r"K=str, V=int\)"):
        instrument_function(bad_first_value, {"args": {}})({"a": 1})


def test_no_evidence():
    assert instrument_function(bad_first, {"args": {}})([]) == 1
