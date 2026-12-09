import re
from collections.abc import Callable
from typing import Any

from pydantic_core import to_jsonable_python

from predicate.all_predicate import AllPredicate
from predicate.always_false_predicate import AlwaysFalsePredicate
from predicate.always_true_predicate import AlwaysTruePredicate
from predicate.and_predicate import AndPredicate
from predicate.any_predicate import AnyPredicate
from predicate.dict_of_predicate import DictOfPredicate
from predicate.eq_predicate import EqPredicate
from predicate.ge_predicate import GePredicate
from predicate.gt_predicate import GtPredicate
from predicate.has_length_predicate import HasLengthPredicate
from predicate.in_predicate import InPredicate
from predicate.is_instance_predicate import IsInstancePredicate
from predicate.is_none_predicate import IsNonePredicate
from predicate.is_not_none_predicate import IsNotNonePredicate
from predicate.le_predicate import LePredicate
from predicate.list_of_predicate import ListOfPredicate
from predicate.lt_predicate import LtPredicate
from predicate.ne_predicate import NePredicate
from predicate.not_predicate import NotPredicate
from predicate.or_predicate import OrPredicate
from predicate.predicate import Predicate
from predicate.range_predicate import GeLePredicate, GeLtPredicate, GtLePredicate, GtLtPredicate, RangePredicate
from predicate.regex_predicate import RegexPredicate
from predicate.tuple_of_predicate import TupleOfPredicate
from predicate.xor_predicate import XorPredicate

_BOUNDS: dict[type, str] = {
    GePredicate: "minimum",
    GtPredicate: "exclusiveMinimum",
    LePredicate: "maximum",
    LtPredicate: "exclusiveMaximum",
}

_RANGES: dict[type, tuple[str, str]] = {
    GeLePredicate: ("minimum", "maximum"),
    GeLtPredicate: ("minimum", "exclusiveMaximum"),
    GtLePredicate: ("exclusiveMinimum", "maximum"),
    GtLtPredicate: ("exclusiveMinimum", "exclusiveMaximum"),
}


def _number(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool)


def _jsonable(value: object) -> bool:
    try:
        to_jsonable_python(value)
    except Exception:  # noqa: BLE001
        return False
    return True


def _merge(left: dict[str, Any], right: dict[str, Any]) -> dict[str, Any]:
    if left.keys() & right.keys():
        return {"allOf": [left, right]}  # ponytail: no bound tightening, allOf is valid and simple
    return left | right


def _and(p: AndPredicate[Any]) -> dict[str, Any] | None:
    left, right = _schema(p.left), _schema(p.right)
    if left is None or right is None:
        return left or right  # an unmapped side only makes the schema looser, which is safe
    return _merge(left, right)


def _or(p: OrPredicate[Any]) -> dict[str, Any] | None:
    left, right = _schema(p.left), _schema(p.right)
    # a dropped side would make anyOf too strict, so drop the whole thing
    return None if left is None or right is None else {"anyOf": [left, right]}


def _not(p: NotPredicate[Any]) -> dict[str, Any] | None:
    inner = _schema(p.predicate)
    return None if inner is None else {"not": inner}


def _wrap(key: str) -> Callable[[Any], dict[str, Any] | None]:
    def wrap(p: Any) -> dict[str, Any] | None:
        inner = _schema(p.predicate)
        return None if inner is None else {key: inner}

    return wrap


def _bound(p: Any) -> dict[str, Any] | None:
    return {_BOUNDS[type(p)]: p.v} if _number(p.v) else None


def _range(p: RangePredicate[Any]) -> dict[str, Any] | None:
    lower, upper = _RANGES[type(p)]
    return {lower: p.lower, upper: p.upper} if _number(p.lower) and _number(p.upper) else None


def _eq(p: EqPredicate[Any]) -> dict[str, Any] | None:
    return {"const": p.v} if _jsonable(p.v) else None


def _in(p: InPredicate[Any]) -> dict[str, Any] | None:
    if not isinstance(p.v, list | tuple | set | frozenset) or not _jsonable(list(p.v)):
        return None
    # a set iterates in hash order, which varies per process for strings: sort for a stable schema
    return {"enum": sorted(p.v, key=repr) if isinstance(p.v, set | frozenset) else list(p.v)}


_INLINE_FLAGS = re.compile(r"\(\?[aiLmsux-]+[:)]")


def _regex(p: RegexPredicate[Any]) -> dict[str, Any] | None:
    # IGNORECASE, DOTALL, ... and inline flags like (?i) or (?i:...) have no JSON Schema equivalent: leave it out
    if p.regex.flags & ~re.UNICODE or _INLINE_FLAGS.search(p.regex.pattern):
        return None
    # regex_p uses re.match (anchored at the start), JSON Schema pattern is a search
    return {"pattern": f"^(?:{p.regex.pattern})"}


def _ne(p: NePredicate[Any]) -> dict[str, Any] | None:
    return {"not": {"const": p.v}} if _jsonable(p.v) else None


def _xor(p: XorPredicate[Any]) -> dict[str, Any] | None:
    left, right = _schema(p.left), _schema(p.right)
    # oneOf: exactly one matches. A dropped side would make it too strict, so drop the whole thing
    return None if left is None or right is None else {"oneOf": [left, right]}


_TYPES: dict[type, str] = {
    bool: "boolean",
    int: "integer",
    float: "number",
    str: "string",
    list: "array",
    tuple: "array",
    dict: "object",
    type(None): "null",
}


def _instance(p: IsInstancePredicate[Any]) -> dict[str, Any] | None:
    # exact builtin types only: a class we can't name would make "type" too strict
    names = list(dict.fromkeys(_TYPES.get(klass) for klass in p.instance_klass))
    if None in names:
        return None
    return {"type": names[0] if len(names) == 1 else names}


def _int_bounds(schema: dict[str, Any] | None) -> tuple[int | None, int | None] | None:
    """Return (min, max) of the integer bounds in a schema of bound keywords, or None if it holds anything else."""
    bound_keys = {"minimum", "exclusiveMinimum", "maximum", "exclusiveMaximum", "const"}
    if schema is None or not schema.keys() <= bound_keys or not all(_integral(v) for v in schema.values()):
        return None
    lows = [schema.get("minimum"), schema.get("const"), _shift(schema.get("exclusiveMinimum"), 1)]
    highs = [schema.get("maximum"), schema.get("const"), _shift(schema.get("exclusiveMaximum"), -1)]
    return max((v for v in lows if v is not None), default=None), min((v for v in highs if v is not None), default=None)


def _integral(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _shift(value: int | None, by: int) -> int | None:
    return None if value is None else value + by


def _length(p: HasLengthPredicate[Any]) -> dict[str, Any] | None:
    """Map the length to the keywords of all sized JSON types: each only applies to its own type, so it is safe."""
    if (bounds := _int_bounds(_schema(p.length_p))) is None:
        return None
    low, high = bounds
    if high is not None and high < 0:
        return None  # nothing has a negative length; maxLength -1 would be an invalid schema
    limits = {"min": None if low is None else max(low, 0), "max": high}
    return {
        f"{side}{name}": n for name in ("Length", "Items", "Properties") for side, n in limits.items() if n is not None
    }


def _list_of(p: ListOfPredicate[Any]) -> dict[str, Any] | None:
    items = _schema(p.predicate)
    return {"type": "array"} | ({} if items is None else {"items": items})


def _tuple_of(p: TupleOfPredicate[Any]) -> dict[str, Any] | None:
    prefix = [_schema(inner) or {} for inner in p.predicates]
    return {"type": "array", "prefixItems": prefix, "minItems": len(prefix), "maxItems": len(prefix)}


def _dict_of(p: DictOfPredicate) -> dict[str, Any] | None:
    # a value has to satisfy the value predicate of at least one pair
    values = [_schema(value_p) for _, value_p in p.key_value_predicates]
    schema: dict[str, Any] = {"type": "object", "minProperties": 1}  # dict_of_p rejects an empty dict
    if None in values:
        return schema
    return schema | {"additionalProperties": values[0] if len(values) == 1 else {"anyOf": values}}


_MAPPERS: dict[type, Callable[[Any], dict[str, Any] | None]] = {
    **dict.fromkeys(_BOUNDS, _bound),
    **dict.fromkeys(_RANGES, _range),
    EqPredicate: _eq,
    InPredicate: _in,
    RegexPredicate: _regex,
    AndPredicate: _and,
    OrPredicate: _or,
    NotPredicate: _not,
    NePredicate: _ne,
    XorPredicate: _xor,
    IsInstancePredicate: _instance,
    HasLengthPredicate: _length,
    ListOfPredicate: _list_of,
    TupleOfPredicate: _tuple_of,
    DictOfPredicate: _dict_of,
    IsNonePredicate: lambda _: {"type": "null"},
    IsNotNonePredicate: lambda _: {"not": {"type": "null"}},
    AlwaysTruePredicate: lambda _: {},
    AlwaysFalsePredicate: lambda _: {"not": {}},
    AllPredicate: _wrap("items"),
    AnyPredicate: _wrap("contains"),
}


def _schema(predicate: Predicate[Any]) -> dict[str, Any] | None:
    mapper = _MAPPERS.get(type(predicate))
    return mapper(predicate) if mapper else None


def predicate_to_json_schema(predicate: Predicate[Any]) -> dict[str, Any]:
    """Map a predicate to JSON Schema keywords; predicates without a mapping are left out ({})."""
    return _schema(predicate) or {}
