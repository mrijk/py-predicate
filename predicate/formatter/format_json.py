from collections.abc import Callable, Iterable, Mapping, Sequence
from types import UnionType
from typing import Any, Final, cast, get_args

from more_itertools import first_true

from predicate.all_predicate import AllPredicate
from predicate.always_false_predicate import AlwaysFalsePredicate
from predicate.always_true_predicate import AlwaysTruePredicate
from predicate.and_predicate import AndPredicate
from predicate.any_predicate import AnyPredicate
from predicate.compile_predicate import CompiledPredicate
from predicate.count_predicate import CountPredicate
from predicate.dict_of_predicate import DictOfPredicate
from predicate.eq_predicate import EqPredicate
from predicate.exactly_predicate import ExactlyPredicate
from predicate.formatter.fn_source import get_fn_source
from predicate.formatter.helpers import match_arguments
from predicate.frozendict_of_predicate import FrozenDictOfPredicate
from predicate.frozenset_of_predicate import FrozenSetOfPredicate
from predicate.function_predicate import FnPredicate
from predicate.ge_predicate import GePredicate
from predicate.gt_predicate import GtPredicate
from predicate.has_key_predicate import HasKeyPredicate
from predicate.has_length_predicate import HasLengthPredicate
from predicate.has_path_predicate import HasPathPredicate
from predicate.helpers import fn_name
from predicate.implies_predicate import ImpliesPredicate
from predicate.in_predicate import InPredicate
from predicate.is_close_predicate import IsClosePredicate
from predicate.is_falsy_predicate import IsFalsyPredicate
from predicate.is_instance_predicate import IsInstancePredicate
from predicate.is_none_predicate import IsNonePredicate
from predicate.is_not_none_predicate import IsNotNonePredicate
from predicate.is_same_predicate import IsSamePredicate
from predicate.is_subclass_predicate import IsSubclassPredicate
from predicate.is_truthy_predicate import IsTruthyPredicate
from predicate.items_predicate import ItemsPredicate
from predicate.juxt_predicate import JuxtPredicate
from predicate.keys_predicate import KeysPredicate
from predicate.le_predicate import LePredicate
from predicate.list_of_predicate import ListOfPredicate
from predicate.lt_predicate import LtPredicate
from predicate.match_predicate import MatchPredicate
from predicate.named_predicate import NamedPredicate
from predicate.ne_predicate import NePredicate
from predicate.not_in_predicate import NotInPredicate
from predicate.not_predicate import NotPredicate
from predicate.optional_predicate import OptionalPredicate
from predicate.or_predicate import OrPredicate
from predicate.predicate import Predicate
from predicate.range_predicate import GeLePredicate, GeLtPredicate, GtLePredicate, GtLtPredicate
from predicate.reduce_predicate import ReducePredicate
from predicate.regex_predicate import RegexPredicate
from predicate.set_of_predicate import SetOfPredicate
from predicate.set_operation_predicates import (
    DifferencePredicate,
    IntersectionPredicate,
    SymmetricDifferencePredicate,
    UnionPredicate,
)
from predicate.set_predicates import (
    EqualsSetPredicate,
    IntersectsPredicate,
    IsPartitionOfPredicate,
    IsRealSubsetPredicate,
    IsRealSupersetPredicate,
    IsSubsetPredicate,
    IsSupersetPredicate,
    MultisetSubsetPredicate,
)
from predicate.struct_predicate import StructPredicate
from predicate.tee_predicate import TeePredicate
from predicate.tuple_of_predicate import TupleOfPredicate
from predicate.unique_predicate import UniquePredicate
from predicate.values_predicate import ValuesPredicate
from predicate.xor_predicate import XorPredicate


def dict_to_json(predicates: Mapping[str, Predicate[Any]]) -> dict[str, Any]:
    return {key: to_json(value) for key, value in predicates.items()}


def list_to_json(predicates: Sequence[Predicate[Any]]) -> list[dict[str, Any]]:
    return [to_json(predicate) for predicate in predicates]


def to_json(predicate: Predicate[Any]) -> dict[str, Any]:
    """Format predicate as json."""
    return dict([_to_value(predicate)])


type Formatter = Callable[[Any], tuple[str, Any]]  # predicate -> (type name, value)


def _to_value(predicate: Predicate[Any]) -> tuple[str, Any]:
    if isinstance(predicate, CompiledPredicate):
        return _to_value(predicate.predicate)
    # The most specific registered class wins, like a class pattern in a match
    if formatter := first_true(map(_FORMATTERS.get, type(predicate).__mro__)):
        return formatter(predicate)
    return "unknown", {}


def _entry(name: str, build: Callable[..., Any]) -> Formatter:
    """Format as (name, build(*match arguments of the predicate))."""
    return lambda predicate: (name, build(*match_arguments(predicate)))


def _set_operation(name: str) -> Formatter:
    return _entry(name, lambda v, predicate: {"v": list(v), "predicate": to_json(predicate)})


def _const(name: str, value: Any = None) -> Formatter:
    return _entry(name, lambda *_: value)  # a constant ignores the match arguments, e.g. the function of tee


def _unary(name: str) -> Formatter:
    return _entry(name, lambda *args: {"predicate": to_json(args[-1])})


def _binary(name: str) -> Formatter:
    return _entry(name, lambda left, right: {"left": to_json(left), "right": to_json(right)})


def _value(name: str) -> Formatter:
    return _entry(name, lambda v: {"v": v})


def _members(name: str) -> Formatter:
    return _entry(name, lambda v: {"v": list(cast(Iterable[Any], v))})


def _bounds(name: str) -> Formatter:
    return _entry(name, lambda lower, upper: {"lower": lower, "upper": upper})


def _dict_of(name: str) -> Formatter:
    return _entry(name, lambda pairs: {"kv": [[to_json(k), to_json(v)] for k, v in pairs]})


def _fn(predicate: FnPredicate[Any]) -> tuple[str, Any]:
    fn_info: dict[str, Any] = {"name": fn_name(predicate.predicate_fn)}
    fn_info.update(get_fn_source(predicate.predicate_fn))
    return "fn", fn_info


def _unique(predicate: UniquePredicate[Any]) -> tuple[str, Any]:
    return ("unique", None) if predicate.key is None else ("unique_by", {"key": predicate.key_name})


def _juxt(predicate: JuxtPredicate[Any]) -> tuple[str, Any]:
    return "juxt", {"predicates": list_to_json(predicate.predicates), "evaluate": to_json(predicate.evaluate)}


def _regex(predicate: RegexPredicate[Any]) -> tuple[str, Any]:
    return "regex", {"pattern": predicate.pattern}


_FORMATTERS: Final[Mapping[type, Formatter]] = {
    AllPredicate: _unary("all"),
    AlwaysFalsePredicate: _const("false", False),
    AlwaysTruePredicate: _const("true", True),
    AndPredicate: _binary("and"),
    AnyPredicate: _unary("any"),
    CountPredicate: _entry("count", lambda p, length_p: {"predicate": to_json(p), "length_p": to_json(length_p)}),
    DictOfPredicate: _dict_of("dict_of"),
    FrozenDictOfPredicate: _dict_of("frozendict_of"),
    EqPredicate: _value("eq"),
    ExactlyPredicate: _entry("exactly", lambda n, p: {"n": n, "predicate": to_json(p)}),
    ReducePredicate: _entry("reduce", lambda fn, initial: {"fn": fn_name(fn), "initial": initial}),
    FnPredicate: _fn,
    UniquePredicate: _unique,
    HasKeyPredicate: _entry("has_key", lambda key_p: {"key_p": to_json(key_p)}),
    ItemsPredicate: _entry("items", lambda predicate: {"predicate": to_json(predicate)}),
    KeysPredicate: _entry("keys", lambda predicate: {"predicate": to_json(predicate)}),
    ValuesPredicate: _entry("values", lambda predicate: {"predicate": to_json(predicate)}),
    HasLengthPredicate: _entry("has_length", lambda length_p: {"length_p": to_json(length_p)}),
    HasPathPredicate: _entry("has_path", lambda path: {"path": [to_json(p) for p in path]}),
    ImpliesPredicate: _unary("implies"),
    InPredicate: _members("in"),
    IntersectsPredicate: _entry("intersects", lambda v: {"v": list(v)}),
    IntersectionPredicate: _set_operation("intersection"),
    UnionPredicate: _set_operation("union"),
    DifferencePredicate: _set_operation("difference"),
    SymmetricDifferencePredicate: _set_operation("symmetric_difference"),
    EqualsSetPredicate: _entry("equals_set", lambda v: {"v": list(v)}),
    IsPartitionOfPredicate: _entry("is_partition_of", lambda v: {"v": list(v)}),
    MultisetSubsetPredicate: _entry("multiset_subset", lambda v: {"v": list(v.elements())}),
    IsClosePredicate: _entry(
        "is_close", lambda target, rel_tol, abs_tol: {"target": target, "rel_tol": rel_tol, "abs_tol": abs_tol}
    ),
    IsFalsyPredicate: _const("is_falsy"),
    IsInstancePredicate: _entry("is_instance", lambda klasses: {"klass": [k.__name__ for k in klasses]}),
    IsNonePredicate: _const("is_none"),
    IsNotNonePredicate: _const("is_not_none"),
    IsRealSubsetPredicate: _entry("is_real_subset", lambda v: {"v": list(v)}),
    IsRealSupersetPredicate: _entry("is_real_superset", lambda v: {"v": list(v)}),
    IsSamePredicate: _unary("is_same"),
    IsSubclassPredicate: lambda predicate: _to_subclass(*match_arguments(predicate)),
    IsSubsetPredicate: _entry("is_subset", lambda v: {"v": list(v)}),
    IsSupersetPredicate: _entry("is_superset", lambda v: {"v": list(v)}),
    IsTruthyPredicate: _const("is_truthy"),
    JuxtPredicate: _juxt,
    GeLePredicate: _bounds("ge_le"),
    GeLtPredicate: _bounds("ge_lt"),
    GePredicate: _value("ge"),
    GtLePredicate: _bounds("gt_le"),
    GtLtPredicate: _bounds("gt_lt"),
    GtPredicate: _value("gt"),
    LePredicate: _value("le"),
    ListOfPredicate: _unary("list_of"),
    LtPredicate: _value("lt"),
    MatchPredicate: _entry(
        "match", lambda predicates, full_match: {"predicates": list_to_json(predicates), "full_match": full_match}
    ),
    NamedPredicate: _entry("variable", lambda name, *_: name),
    NePredicate: _value("ne"),
    NotInPredicate: _members("not_in"),
    NotPredicate: _unary("not"),
    OptionalPredicate: _unary("optional"),
    OrPredicate: _binary("or"),
    RegexPredicate: _regex,
    SetOfPredicate: _unary("set_of"),
    FrozenSetOfPredicate: _unary("frozenset_of"),
    StructPredicate: _entry(
        "struct_p", lambda required, optional: {"required": dict_to_json(required), "optional": dict_to_json(optional)}
    ),
    TeePredicate: _const("tee"),
    TupleOfPredicate: _entry("tuple_of", lambda predicates: {"predicates": list_to_json(predicates)}),
    XorPredicate: _binary("xor"),
}


def _to_subclass(class_or_tuple: type | UnionType | tuple[type, ...]) -> tuple[str, Any]:
    match class_or_tuple:
        case tuple(klasses):
            names = [k.__name__ for k in klasses]
        case UnionType() as union_type:
            names = [k.__name__ for k in get_args(union_type)]
        case klass:
            names = [klass.__name__]
    return "is_subclass", {"klass": names}
