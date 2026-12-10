"""Numeric bounds (ge_p, gt_p, le_p, lt_p and the range predicates) merged into one native strategy."""

from collections.abc import Callable, Sequence
from datetime import date, datetime, timedelta
from decimal import Decimal
from functools import reduce
from typing import Any, Literal

from hypothesis import strategies as st
from hypothesis.strategies import SearchStrategy

from predicate.ge_predicate import GePredicate
from predicate.gt_predicate import GtPredicate
from predicate.le_predicate import LePredicate
from predicate.lt_predicate import LtPredicate
from predicate.predicate import Predicate
from predicate.range_predicate import GeLePredicate, GeLtPredicate, GtLePredicate, GtLtPredicate

type _Constraint = tuple[Literal["lo", "hi"], Any, bool]  # (side, value, exclusive)
type _Bounds = dict[str, tuple[Any, bool]]


def _kind(value: object) -> str | None:
    """Return the family of a bound, which decides the strategy; None if it isn't one we can generate."""
    match value:
        case datetime(tzinfo=None):  # hypothesis bounds must be naive; datetime goes before date, its base class
            return "datetime"
        case date() if not isinstance(value, datetime):
            return "date"
        case timedelta():
            return "timedelta"
        case Decimal() if value.is_finite():
            return "decimal"
        case int() | float():
            return "number"
        case _:
            return None


def constraints(predicate: Predicate[Any]) -> list[_Constraint]:
    """Return the bounds a predicate expresses, or [] if it is not a bound on a number, Decimal, date or time span."""
    found: list[_Constraint]
    match predicate:
        case GePredicate(v):
            found = [("lo", v, False)]
        case GtPredicate(v):
            found = [("lo", v, True)]
        case LePredicate(v):
            found = [("hi", v, False)]
        case LtPredicate(v):
            found = [("hi", v, True)]
        case GeLePredicate(lower, upper):
            found = [("lo", lower, False), ("hi", upper, False)]
        case GeLtPredicate(lower, upper):
            found = [("lo", lower, False), ("hi", upper, True)]
        case GtLePredicate(lower, upper):
            found = [("lo", lower, True), ("hi", upper, False)]
        case GtLtPredicate(lower, upper):
            found = [("lo", lower, True), ("hi", upper, True)]
        case _:
            return []
    return found if all(_kind(value) is not None for _, value, _ in found) else []


def _tighten(bounds: _Bounds, constraint: _Constraint) -> _Bounds:
    side, v, exclusive = constraint
    current, _ = bounds[side]
    tighter = current is None or (v > current if side == "lo" else v < current) or (v == current and exclusive)
    return bounds | {side: (v, exclusive)} if tighter else bounds


def _common_kind(constraints: Sequence[_Constraint]) -> str | None:
    """Return the one family all bounds belong to, or None if they can't be compared (then nothing satisfies them)."""
    kinds = {_kind(value) for _, value, _ in constraints}
    ints_only = all(isinstance(v, int) for _, v, _ in constraints if _kind(v) == "number")
    if kinds == {"number", "decimal"} and ints_only:
        return "decimal"  # Decimal and int compare; Decimal and float are left out (binary rounding)
    return kinds.pop() if len(kinds) == 1 else None


def strategy(constraints: Sequence[_Constraint]) -> SearchStrategy[Any]:
    if (kind := _common_kind(constraints)) is None:
        return st.nothing()  # before tightening: bounds of different kinds can't even be compared with each other
    bounds = reduce(_tighten, constraints, {"lo": (None, False), "hi": (None, False)})
    (lo, lo_x), (hi, hi_x) = bounds["lo"], bounds["hi"]
    match kind:
        case "number":
            is_int = all(isinstance(bound, int) for bound in (lo, hi) if bound is not None)
            return _stepped(st.integers, 1, lo, lo_x, hi, hi_x) if is_int else _floats(lo, lo_x, hi, hi_x)
        case "decimal":
            return _decimals(lo, lo_x, hi, hi_x)
        case "date":
            return _stepped(st.dates, timedelta(days=1), lo, lo_x, hi, hi_x)
        case "datetime":
            return _stepped(st.datetimes, timedelta(microseconds=1), lo, lo_x, hi, hi_x)
        case "timedelta":
            return _stepped(st.timedeltas, timedelta.resolution, lo, lo_x, hi, hi_x)
        case _:
            return st.nothing()  # not reached: every kind _common_kind returns is handled above


def _empty(lo: Any, lo_x: bool, hi: Any, hi_x: bool) -> bool:
    """Return whether no value lies between two bounds, either of which can be missing or exclusive."""
    return lo is not None and hi is not None and (lo > hi or (lo == hi and (lo_x or hi_x)))


def _floats(lo: Any, lo_x: bool, hi: Any, hi_x: bool) -> SearchStrategy[Any]:
    return (
        st.nothing()
        if _empty(lo, lo_x, hi, hi_x)
        else st.floats(lo, hi, exclude_min=lo_x, exclude_max=hi_x, allow_nan=False)
    )


def _decimals(lo: Any, lo_x: bool, hi: Any, hi_x: bool) -> SearchStrategy[Any]:
    lo = None if lo is None else Decimal(lo)
    hi = None if hi is None else Decimal(hi)
    if _empty(lo, lo_x, hi, hi_x):
        return st.nothing()
    decimals = st.decimals(lo, hi, allow_nan=False, allow_infinity=False)
    # no exclusive bounds in hypothesis; the filter only drops the one excluded value
    return decimals.filter(lambda d: not ((lo_x and d == lo) or (hi_x and d == hi)))


def _stepped(
    builder: Callable[..., SearchStrategy[Any]], resolution: timedelta | int, lo: Any, lo_x: bool, hi: Any, hi_x: bool
) -> SearchStrategy[Any]:
    """Integers, dates and time spans have a smallest step: an exclusive bound is an inclusive one a step further."""
    try:
        lo = lo + resolution if lo is not None and lo_x else lo
        hi = hi - resolution if hi is not None and hi_x else hi
    except OverflowError:  # an exclusive bound at the very edge of the type leaves nothing
        return st.nothing()
    if lo is not None and hi is not None and lo > hi:
        return st.nothing()
    limits = {"min_value": lo, "max_value": hi}
    return builder(**{name: bound for name, bound in limits.items() if bound is not None})
