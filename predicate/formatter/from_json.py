import operator
from collections.abc import Callable, Iterable, Mapping
from functools import partial
from typing import Any, Final

from predicate.all_predicate import all_p
from predicate.always_false_predicate import always_false_p
from predicate.always_true_predicate import always_true_p
from predicate.any_predicate import any_p
from predicate.count_predicate import count_p
from predicate.dict_of_predicate import is_dict_of_p
from predicate.eq_predicate import eq_p
from predicate.exactly_predicate import exactly_n
from predicate.frozendict_of_predicate import is_frozendict_of_p
from predicate.frozenset_of_predicate import is_frozenset_of_p
from predicate.ge_predicate import ge_p
from predicate.gt_predicate import gt_p
from predicate.has_key_predicate import has_key_p
from predicate.has_length_predicate import has_length_p
from predicate.has_path_predicate import has_path_p
from predicate.implies_predicate import implies_p
from predicate.in_predicate import in_p
from predicate.is_close_predicate import is_close_p
from predicate.is_falsy_predicate import is_falsy_p
from predicate.is_instance_predicate import is_instance_p
from predicate.is_none_predicate import is_none_p
from predicate.is_not_none_predicate import is_not_none_p
from predicate.is_same_predicate import is_same_p
from predicate.is_subclass_predicate import is_subclass_p
from predicate.is_truthy_predicate import is_truthy_p
from predicate.items_predicate import items_p
from predicate.juxt_predicate import juxt_p
from predicate.keys_predicate import keys_p
from predicate.le_predicate import le_p
from predicate.list_of_predicate import is_list_of_p
from predicate.lt_predicate import lt_p
from predicate.match_predicate import match_p
from predicate.named_predicate import NamedPredicate
from predicate.ne_predicate import ne_p
from predicate.not_in_predicate import not_in_p
from predicate.optional_predicate import optional
from predicate.predicate import Predicate
from predicate.range_predicate import ge_le_p, ge_lt_p, gt_le_p, gt_lt_p
from predicate.regex_predicate import regex_p
from predicate.result import Error, Ok, Result, collect, sequence, unwrap
from predicate.set_of_predicate import is_set_of_p
from predicate.set_operation_predicates import difference_p, intersection_p, symmetric_difference_p, union_p
from predicate.set_predicates import (
    equals_set_p,
    intersects_p,
    is_partition_of_p,
    is_real_subset_p,
    is_real_superset_p,
    is_subset_p,
    is_superset_p,
    multiset_subset_p,
)
from predicate.struct_predicate import is_struct_p
from predicate.tuple_of_predicate import is_tuple_of_p
from predicate.unique_predicate import unique_p
from predicate.values_predicate import values_p

type ParseResult = Result[Predicate[Any], ValueError]
type Parser = Callable[[Any], ParseResult]  # parses the value of a {type: value} JSON object


def parse_json(data: Mapping[str, Any]) -> ParseResult:
    """Parse a predicate from its JSON representation: an Error for an unknown or non-deserializable type."""
    if len(data) != 1:
        return Error(ValueError(f"A predicate is a JSON object with exactly one key, got {len(data)}: {dict(data)!r}"))
    ((key, value),) = data.items()

    parser = _PARSERS.get(key)
    return parser(value) if parser else Error(ValueError(f"Unknown predicate type: {key!r}"))


def from_json(data: Mapping[str, Any]) -> Predicate[Any]:
    """Parse a predicate from its JSON representation; raise a ValueError if that fails."""
    return unwrap(parse_json(data))


def _unary(value: Mapping[str, Any], build: Callable[[Predicate[Any]], Predicate[Any]]) -> ParseResult:
    return parse_json(value["predicate"]).map(build)


def _binary(value: Mapping[str, Any], build: Callable[[Predicate[Any], Predicate[Any]], Predicate[Any]]) -> ParseResult:
    return sequence([parse_json(value["left"]), parse_json(value["right"])]).map(lambda p: build(p[0], p[1]))


def _many(items: Iterable[Mapping[str, Any]], build: Callable[..., Predicate[Any]]) -> ParseResult:
    return sequence(map(parse_json, items)).map(lambda predicates: build(*predicates))


def _pairs(items: Iterable[Any]) -> Result[list[tuple[Predicate[Any], Predicate[Any]]], ValueError]:
    return sequence(sequence([parse_json(k), parse_json(v)]).map(lambda p: (p[0], p[1])) for k, v in items)


def _count_p_from_json(value: Mapping[str, Any]) -> ParseResult:
    return sequence([parse_json(value["predicate"]), parse_json(value["length_p"])]).map(
        lambda p: count_p(predicate=p[0], length_p=p[1])
    )


def _is_subclass_from_json(value: Mapping[str, Any]) -> ParseResult:
    return sequence(map(_resolve_class, value["klass"])).map(
        lambda klasses: is_subclass_p(tuple(klasses) if len(klasses) > 1 else klasses[0])
    )


def _juxt_p_from_json(value: Mapping[str, Any]) -> ParseResult:
    return sequence(map(parse_json, value["predicates"])).and_then(
        lambda predicates: parse_json(value["evaluate"]).map(lambda evaluate: juxt_p(*predicates, evaluate=evaluate))
    )


def _struct_p_from_json(value: Mapping[str, Any]) -> ParseResult:
    required = collect({k: parse_json(v) for k, v in value["required"].items()})
    optional_fields = collect({k: parse_json(v) for k, v in value["optional"].items()})
    return required.and_then(lambda r: optional_fields.map(lambda o: is_struct_p(required=r, optional=o)))


_CLASS_REGISTRY: Final[Mapping[str, type]] = {
    "bool": bool,
    "bytes": bytes,
    "complex": complex,
    "dict": dict,
    "float": float,
    "frozenset": frozenset,
    "int": int,
    "list": list,
    "set": set,
    "str": str,
    "tuple": tuple,
}


def _resolve_class(name: str) -> Result[type, ValueError]:
    if klass := _CLASS_REGISTRY.get(name):
        return Ok(klass)
    return Error(ValueError(f"Unknown class: {name!r}"))


def _const(predicate: Predicate[Any]) -> Parser:
    return lambda _: Ok(predicate)


def _leaf(build: Callable[[Any], Predicate[Any]]) -> Parser:
    return lambda value: Ok(build(value["v"]))


def _set_leaf(build: Callable[[set[Any]], Predicate[Any]]) -> Parser:
    return lambda value: Ok(build(set(value["v"])))


def _set_operation(build: Callable[[set[Any], Predicate[Any]], Predicate[Any]]) -> Parser:
    return lambda value: parse_json(value["predicate"]).map(lambda predicate: build(set(value["v"]), predicate))


def _bounds(build: Callable[..., Predicate[Any]]) -> Parser:
    return lambda value: Ok(build(lower=value["lower"], upper=value["upper"]))


def _unary_of(build: Callable[[Predicate[Any]], Predicate[Any]]) -> Parser:
    return lambda value: _unary(value, build)


def _binary_of(build: Callable[[Predicate[Any], Predicate[Any]], Predicate[Any]]) -> Parser:
    return lambda value: _binary(value, build)


def _not_deserializable(message: str) -> Parser:
    return lambda _: Error(ValueError(message))


_PARSERS: Final[Mapping[str, Parser]] = {
    "all": _unary_of(all_p),
    "false": _const(always_false_p),
    "true": _const(always_true_p),
    "and": _binary_of(operator.and_),
    "any": _unary_of(any_p),
    "count": _count_p_from_json,
    "dict_of": lambda value: _pairs(value["kv"]).map(lambda pairs: is_dict_of_p(*pairs)),
    "frozendict_of": lambda value: _pairs(value["kv"]).map(lambda pairs: is_frozendict_of_p(*pairs)),
    "eq": _leaf(eq_p),
    "exactly": lambda value: _unary(value, partial(exactly_n, value["n"])),
    "ge_le": _bounds(ge_le_p),
    "ge_lt": _bounds(ge_lt_p),
    "ge": _leaf(ge_p),
    "gt_le": _bounds(gt_le_p),
    "gt_lt": _bounds(gt_lt_p),
    "gt": _leaf(gt_p),
    "has_key": lambda value: parse_json(value["key_p"]).map(has_key_p),
    "items": lambda value: parse_json(value["predicate"]).map(items_p),
    "keys": lambda value: parse_json(value["predicate"]).map(keys_p),
    "values": lambda value: parse_json(value["predicate"]).map(values_p),
    "has_length": lambda value: parse_json(value["length_p"]).map(has_length_p),
    "has_path": lambda value: _many(value["path"], has_path_p),
    "implies": _unary_of(implies_p),
    "in": _leaf(in_p),
    "intersection": _set_operation(intersection_p),
    "union": _set_operation(union_p),
    "difference": _set_operation(difference_p),
    "symmetric_difference": _set_operation(symmetric_difference_p),
    "equals_set": _set_leaf(equals_set_p),
    "is_partition_of": _set_leaf(is_partition_of_p),
    "multiset_subset": lambda value: Ok(multiset_subset_p(value["v"])),
    "intersects": _set_leaf(intersects_p),
    "is_close": lambda value: Ok(is_close_p(value["target"], rel_tol=value["rel_tol"], abs_tol=value["abs_tol"])),
    "is_falsy": _const(is_falsy_p),
    "is_instance": lambda value: sequence(map(_resolve_class, value["klass"])).map(
        lambda klasses: is_instance_p(*klasses)
    ),
    "is_none": _const(is_none_p),
    "is_not_none": _const(is_not_none_p),
    "is_real_subset": _set_leaf(is_real_subset_p),
    "is_real_superset": _set_leaf(is_real_superset_p),
    "is_same": _unary_of(is_same_p),
    "is_subclass": _is_subclass_from_json,
    "is_subset": _set_leaf(is_subset_p),
    "is_superset": _set_leaf(is_superset_p),
    "is_truthy": _const(is_truthy_p),
    "juxt": _juxt_p_from_json,
    "le": _leaf(le_p),
    "list_of": _unary_of(is_list_of_p),
    "lt": _leaf(lt_p),
    "match": lambda value: _many(value["predicates"], partial(match_p, full_match=value["full_match"])),
    "ne": _leaf(ne_p),
    "not": _unary_of(operator.invert),
    "not_in": _leaf(not_in_p),
    "optional": _unary_of(optional),
    "or": _binary_of(operator.or_),
    "reduce": _not_deserializable("reduce_p cannot be deserialized from JSON: function reference required"),
    "regex": lambda value: Ok(regex_p(value["pattern"])),
    "set_of": _unary_of(is_set_of_p),
    "frozenset_of": _unary_of(is_frozenset_of_p),
    "struct_p": _struct_p_from_json,
    "tuple_of": lambda value: _many(value["predicates"], is_tuple_of_p),
    "unique": _const(unique_p),
    "unique_by": _not_deserializable("unique_by_p cannot be deserialized from JSON: key function required"),
    "variable": lambda value: Ok(NamedPredicate(name=value)),
    "xor": _binary_of(operator.xor),
}
