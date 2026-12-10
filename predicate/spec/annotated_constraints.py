"""Predicates for annotated-types constraints in Annotated[T, ...] metadata (#384).

annotated-types isn't a dependency: its constraints are recognised by their module and class name.
"""

import math
import zoneinfo
from collections.abc import Callable, Iterator, Mapping
from datetime import UTC, datetime, tzinfo
from types import EllipsisType, MappingProxyType
from typing import Any

from predicate.divisibility_predicate import multiple_of_p
from predicate.fn_predicate import is_finite_p, is_inf_p, is_nan_p
from predicate.function_predicate import fn_p
from predicate.ge_predicate import ge_p
from predicate.generator.helpers import random_datetimes
from predicate.gt_predicate import gt_p
from predicate.has_length_predicate import has_length_p
from predicate.le_predicate import le_p
from predicate.lt_predicate import lt_p
from predicate.predicate import Predicate
from predicate.str_predicates import is_digit_p, is_lower_p, is_upper_p

# The functions annotated-types' LowerCase, UpperCase, IsDigits, IsFinite, IsNan and IsInfinite wrap
_known_functions: tuple[tuple[Callable[..., Any], Predicate[Any]], ...] = (
    (str.islower, is_lower_p),
    (str.isupper, is_upper_p),
    (str.isdigit, is_digit_p),
    (math.isfinite, is_finite_p),
    (math.isnan, is_nan_p),
    (math.isinf, is_inf_p),
)


def _is_annotated_types(obj: Any, name: str | None = None) -> bool:
    return type(obj).__module__ == "annotated_types" and (name is None or type(obj).__name__ == name)


def constraint_predicates(metadata: Any) -> Iterator[Predicate[Any]]:
    """Yield the predicates for one Annotated metadata item: a predicate itself or an annotated-types constraint."""
    if isinstance(metadata, Predicate):  # e.g. Annotated[int, ge_p(0)]
        yield metadata
        return
    if not _is_annotated_types(metadata):
        return
    if getattr(metadata, "__is_annotated_types_grouped_metadata__", False):
        # Interval and Len iterate into Gt, Ge, Lt, Le, MinLen and MaxLen
        yield from (predicate for item in metadata for predicate in constraint_predicates(item))
        return
    if make := _constraints.get(type(metadata).__name__):
        yield make(metadata)


def _callable_predicate(func: Any) -> Predicate[Any]:
    if isinstance(func, Predicate):
        return func  # e.g. Predicate(ge_lt_p(0, 150)): a py-predicate predicate used as annotated-types metadata
    if _is_annotated_types(func, "Not"):
        return ~_callable_predicate(func.func)
    return next((predicate for known, predicate in _known_functions if known is func), None) or fn_p(func)


def _timezone_p(tz: str | tzinfo | EllipsisType | None) -> Predicate[Any]:
    """Timezone(None) means naive, Timezone(...) aware, and Timezone('Europe/Amsterdam') or Timezone(UTC) that zone."""
    match tz:
        case None:
            return fn_p(lambda x: x.tzinfo is None, generate_true_fn=random_datetimes)
        case EllipsisType():
            return fn_p(lambda x: x.tzinfo is not None, generate_true_fn=lambda: _in_zone(random_datetimes(), UTC))
        case str():
            return _zone_p(zoneinfo.ZoneInfo(tz))
        case _:
            return _zone_p(tz)


def _zone_p(zone: tzinfo) -> Predicate[Any]:
    # ponytail: compared with ==, so the same offset under another zone object (e.g. a fixed +09:00) doesn't match
    return fn_p(lambda x: x.tzinfo == zone, generate_true_fn=lambda: _in_zone(random_datetimes(), zone))


def _in_zone(values: Iterator[datetime], zone: tzinfo) -> Iterator[datetime]:
    return (value.replace(tzinfo=zone) for value in values)


# One predicate per annotated-types constraint class, by class name
_constraints: Mapping[str, Callable[[Any], Predicate[Any]]] = MappingProxyType(
    {
        "Gt": lambda c: gt_p(c.gt),
        "Ge": lambda c: ge_p(c.ge),
        "Lt": lambda c: lt_p(c.lt),
        "Le": lambda c: le_p(c.le),
        "MinLen": lambda c: has_length_p(ge_p(c.min_length)),
        "MaxLen": lambda c: has_length_p(le_p(c.max_length)),
        "MultipleOf": lambda c: multiple_of_p(c.multiple_of),
        "Timezone": lambda c: _timezone_p(c.tz),
        "Predicate": lambda c: _callable_predicate(c.func),
    }
)
