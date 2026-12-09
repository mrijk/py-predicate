"""Numeric bounds (ge_p, gt_p, le_p, lt_p and the range predicates) merged into one native strategy."""

from collections.abc import Sequence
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


def constraints(predicate: Predicate[Any]) -> list[_Constraint]:
    """Return the numeric bounds a predicate expresses, or [] if it is not a numeric bound."""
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
    return found if all(isinstance(value, int | float) for _, value, _ in found) else []


def _tighten(bounds: _Bounds, constraint: _Constraint) -> _Bounds:
    side, v, exclusive = constraint
    current, _ = bounds[side]
    tighter = current is None or (v > current if side == "lo" else v < current) or (v == current and exclusive)
    return bounds | {side: (v, exclusive)} if tighter else bounds


def strategy(constraints: Sequence[_Constraint]) -> SearchStrategy[Any]:
    bounds = reduce(_tighten, constraints, {"lo": (None, False), "hi": (None, False)})
    (lo, lo_x), (hi, hi_x) = bounds["lo"], bounds["hi"]
    is_int = all(isinstance(bound, int) for bound in (lo, hi) if bound is not None)
    return _integers(lo, lo_x, hi, hi_x) if is_int else _floats(lo, lo_x, hi, hi_x)


def _integers(lo: Any, lo_x: bool, hi: Any, hi_x: bool) -> SearchStrategy[Any]:
    lo = None if lo is None else lo + lo_x
    hi = None if hi is None else hi - hi_x
    empty = lo is not None and hi is not None and lo > hi
    return st.nothing() if empty else st.integers(min_value=lo, max_value=hi)


def _floats(lo: Any, lo_x: bool, hi: Any, hi_x: bool) -> SearchStrategy[Any]:
    empty = lo is not None and hi is not None and (lo > hi or (lo == hi and (lo_x or hi_x)))
    return st.nothing() if empty else st.floats(lo, hi, exclude_min=lo_x, exclude_max=hi_x, allow_nan=False)
