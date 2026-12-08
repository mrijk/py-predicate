from __future__ import annotations

import inspect
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from itertools import count
from types import UnionType
from typing import TYPE_CHECKING, Any, Final, get_args

from more_itertools import first, first_true

from predicate.all_predicate import AllPredicate
from predicate.always_false_predicate import AlwaysFalsePredicate
from predicate.always_true_predicate import AlwaysTruePredicate
from predicate.and_predicate import AndPredicate
from predicate.any_predicate import AnyPredicate
from predicate.comp_predicate import CompPredicate
from predicate.compile_predicate import CompiledPredicate
from predicate.count_predicate import CountPredicate
from predicate.dict_of_predicate import DictOfPredicate
from predicate.eq_predicate import EqPredicate
from predicate.exactly_predicate import ExactlyPredicate
from predicate.formatter.helpers import match_arguments, set_to_str
from predicate.frozendict_of_predicate import FrozenDictOfPredicate
from predicate.frozenset_of_predicate import FrozenSetOfPredicate
from predicate.function_predicate import FnPredicate
from predicate.ge_predicate import GePredicate
from predicate.gt_predicate import GtPredicate
from predicate.has_key_predicate import HasKeyPredicate
from predicate.has_length_predicate import HasLengthPredicate
from predicate.has_path_predicate import HasPathPredicate
from predicate.helpers import fn_name
from predicate.implies import Implies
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
from predicate.lazy_predicate import LazyPredicate, find_predicate_by_ref
from predicate.le_predicate import LePredicate
from predicate.list_of_predicate import ListOfPredicate
from predicate.lt_predicate import LtPredicate
from predicate.match_predicate import MatchPredicate
from predicate.named_predicate import NamedPredicate
from predicate.ne_predicate import NePredicate
from predicate.not_in_predicate import NotInPredicate
from predicate.not_predicate import NotPredicate
from predicate.optimizer.predicate_optimizer import optimize
from predicate.optional_predicate import OptionalPredicate
from predicate.or_predicate import OrPredicate
from predicate.plus_predicate import PlusPredicate
from predicate.predicate import Predicate
from predicate.range_predicate import GeLePredicate, GeLtPredicate, GtLePredicate, GtLtPredicate
from predicate.reduce_predicate import ReducePredicate
from predicate.regex_predicate import RegexPredicate
from predicate.repeat_predicate import RepeatPredicate
from predicate.result import Error, Ok, Result, unwrap
from predicate.root_predicate import RootPredicate, find_root_predicate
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
from predicate.star_predicate import StarPredicate
from predicate.tee_predicate import TeePredicate
from predicate.this_predicate import ThisPredicate, find_this_predicate
from predicate.tuple_of_predicate import TupleOfPredicate
from predicate.unique_predicate import UniquePredicate
from predicate.values_predicate import ValuesPredicate
from predicate.xor_predicate import XorPredicate

if TYPE_CHECKING:
    from graphviz import Digraph  # type: ignore[import-untyped]


def to_dot(predicate: Predicate[Any], predicate_string: str | None = None, show_optimized: bool = False) -> Digraph:
    """Format predicate as a .dot file."""
    label = predicate_string or repr(predicate)

    graph_attr = {"label": label, "labelloc": "t"}

    node_attr = {"shape": "rectangle", "style": "filled", "fillcolor": "#B7D7A8"}

    import graphviz  # noqa: PLC0415 # optional dependency

    dot = graphviz.Digraph(graph_attr=graph_attr, node_attr=node_attr, edge_attr={})

    node_nr = count()

    rendered = _render_original(dot, predicate, node_nr)
    if show_optimized:
        rendered = rendered.and_then(lambda _: _render_optimized(dot, predicate, node_nr))
    unwrap(rendered)  # an Error is a predicate type that has no DOT form

    return dot


type DotResult = Result[str, ValueError]  # the name of the node that was added
type Formatter = Callable[["_Renderer", Any], DotResult]
type Label = str | Callable[..., str]  # static, or built from the match arguments of the predicate


@dataclass
class _Renderer:
    dot: Digraph
    node_nr: Iterator[int]
    node_predicate_mapping: dict[str, Predicate[Any]] = field(default_factory=dict)

    def add_node(self, name: str, *, label: str, predicate: Predicate[Any] | None) -> str:
        unique_name = f"{name}_{next(self.node_nr)}"
        self.dot.node(unique_name, label=label)
        if predicate:
            self.node_predicate_mapping[unique_name] = predicate
        return unique_name

    def add_edges(self, node: str, children: Iterable[tuple[Predicate[Any], Mapping[str, str]]]) -> DotResult:
        """Render the children in order, each followed by its edge from node: stop at the first Error."""
        return _first_error((self._add_edge(node, child, attrs) for child, attrs in children), node)

    def _add_edge(self, node: str, child: Predicate[Any], attrs: Mapping[str, str]) -> Result[None, ValueError]:
        return self.to_value(child).map(lambda child_node: self.dot.edge(node, child_node, **attrs))

    def to_value(self, predicate: Predicate[Any]) -> DotResult:
        if isinstance(predicate, CompiledPredicate):
            return self.to_value(predicate.predicate)
        # The most specific registered class wins, like a class pattern in a match
        if formatter := first_true(map(_FORMATTERS.get, type(predicate).__mro__)):
            return formatter(self, predicate)
        return Error(ValueError(f"Unknown predicate type {predicate}"))


def _first_error(results: Iterable[Result[object, ValueError]], node: str) -> DotResult:
    """Consume results lazily and return the first Error, or Ok(node) when there is none."""
    return first((result for result in results if isinstance(result, Error)), Ok(node))


def render(dot: Digraph, predicate: Predicate[Any], node_nr: Iterator[int]) -> Result[None, ValueError]:
    renderer = _Renderer(dot, node_nr)
    return renderer.to_value(predicate).map(lambda _: _render_lazy_references(dot, renderer.node_predicate_mapping))


def _label(label: Label, args: Sequence[object]) -> str:
    return label if isinstance(label, str) else label(*args)


def _leaf(name: str, label: Label) -> Formatter:
    def format_leaf(renderer: _Renderer, predicate: Predicate[Any]) -> DotResult:
        label_text = _label(label, list(match_arguments(predicate)))
        return Ok(renderer.add_node(name, label=label_text, predicate=predicate))

    return format_leaf


def _unary(name: str, label: Label) -> Formatter:
    """Format a node with one child, the last match argument. The ones before it can be used in the label."""

    def format_unary(renderer: _Renderer, predicate: Predicate[Any]) -> DotResult:
        *args, child = match_arguments(predicate)
        node = renderer.add_node(name, label=_label(label, args), predicate=predicate)
        return renderer.add_edges(node, [(child, {})])

    return format_unary


def _binary(name: str, label: str) -> Formatter:
    def format_binary(renderer: _Renderer, predicate: Predicate[Any]) -> DotResult:
        left, right = match_arguments(predicate)
        node = renderer.add_node(name, label=label, predicate=predicate)
        return renderer.add_edges(node, [(left, {}), (right, {})])

    return format_binary


def _many(name: str, label: str) -> Formatter:
    """Format a node whose children are the predicates in the first match argument."""

    def format_many(renderer: _Renderer, predicate: Predicate[Any]) -> DotResult:
        children = first(match_arguments(predicate))
        node = renderer.add_node(name, label=label, predicate=predicate)
        return renderer.add_edges(node, [(child, {}) for child in children])

    return format_many


def _in_set(name: str, symbol: str) -> Formatter:
    def format_in(renderer: _Renderer, predicate: Predicate[Any]) -> DotResult:
        (v,) = match_arguments(predicate)
        if not isinstance(v, Iterable):
            return Error(ValueError(f"Unknown predicate type {predicate}"))
        return Ok(renderer.add_node(name, label=f"x {symbol} {set_to_str(v)}", predicate=predicate))

    return format_in


def _dict_of(name: str) -> Formatter:
    def format_dict_of(renderer: _Renderer, predicate: Predicate[Any]) -> DotResult:
        node = renderer.add_node(name, label=f"is_{name}", predicate=predicate)

        def add_pair(key: Predicate[Any], value: Predicate[Any]) -> DotResult:
            kv = renderer.add_node("kv", label="kv", predicate=None)
            renderer.dot.edge(node, kv)
            return renderer.add_edges(kv, [(key, {"label": "key"}), (value, {"label": "value"})])

        return _first_error((add_pair(key, value) for key, value in first(match_arguments(predicate))), node)

    return format_dict_of


def _count(renderer: _Renderer, predicate: Predicate[Any]) -> DotResult:
    inner, length_p = match_arguments(predicate)
    node = renderer.add_node("count", label="count", predicate=predicate)
    return renderer.add_edges(node, [(inner, {"label": "predicate"}), (length_p, {"label": "length"})])


def _juxt(renderer: _Renderer, predicate: JuxtPredicate[Any]) -> DotResult:
    graph_attr = {"label": "juxt", "color": "blue", "style": "filled", "fillcolor": "lightblue"}
    with renderer.dot.subgraph(name="cluster_0", graph_attr=graph_attr) as graph:
        for item in predicate.predicates:
            unique_name = f"repr_p_{next(renderer.node_nr)}"
            graph.node(unique_name, label=repr(item))
            graph.edge(unique_name, "evaluate")
        graph.node("evaluate", label=repr(predicate.evaluate))
        return Ok("evaluate")


def _unique(renderer: _Renderer, predicate: UniquePredicate[Any]) -> DotResult:
    name, label = ("unique", "unique") if predicate.key is None else ("unique_by", f"unique by: {predicate.key_name}")
    return Ok(renderer.add_node(name, label=label, predicate=predicate))


def _regex(renderer: _Renderer, predicate: RegexPredicate[Any]) -> DotResult:
    return Ok(renderer.add_node("regex", label=f"~/{predicate.pattern}/", predicate=predicate))


def _subclass_names(class_or_tuple: type | UnionType | tuple[type, ...]) -> str:
    if isinstance(class_or_tuple, tuple):
        return ", ".join(k.__name__ for k in class_or_tuple)
    if isinstance(class_or_tuple, UnionType):
        return ", ".join(k.__name__ for k in get_args(class_or_tuple))
    return class_or_tuple.__name__


_FORMATTERS: Final[Mapping[type, Formatter]] = {
    AllPredicate: _unary("all", "∀"),
    AlwaysFalsePredicate: _leaf("F", "false"),
    AlwaysTruePredicate: _leaf("T", "true"),
    AndPredicate: _binary("and", "∧"),
    AnyPredicate: _unary("any", "∃"),
    CompPredicate: _unary("comp", "f"),
    CountPredicate: _count,
    EqPredicate: _leaf("eq", lambda v: f"x = {v}"),
    ExactlyPredicate: _unary("exactly", lambda n: f"exactly {n}"),
    IsFalsyPredicate: _leaf("falsy", "falsy"),
    IsTruthyPredicate: _leaf("truthy", "truthy"),
    FnPredicate: _leaf("fn", lambda predicate_fn, *_: f"fn: {predicate_fn.__code__.co_name}"),
    UniquePredicate: _unique,
    HasKeyPredicate: _unary("has_key", "has_key"),
    ItemsPredicate: _unary("items", "items"),
    KeysPredicate: _unary("keys", "keys"),
    ValuesPredicate: _unary("values", "values"),
    HasLengthPredicate: _unary("has_length", "has_length"),
    HasPathPredicate: _many("has_path", "has_path"),
    GePredicate: _leaf("ge", lambda v: f"x ≥ {v}"),
    GeLePredicate: _leaf("gele", lambda lower, upper: f"{lower} ≤ x ≤ {upper}"),
    GeLtPredicate: _leaf("gelt", lambda lower, upper: f"{lower} ≤ x < {upper}"),
    GtPredicate: _leaf("gt", lambda v: f"x > {v}"),
    GtLePredicate: _leaf("gtle", lambda lower, upper: f"{lower} < x ≤ {upper}"),
    GtLtPredicate: _leaf("gtlt", lambda lower, upper: f"{lower} < x < {upper}"),
    InPredicate: _in_set("in", "∈"),
    IntersectsPredicate: _leaf("intersects", lambda v: f"x ∩ {set_to_str(v)} ≠ ∅"),
    IntersectionPredicate: _unary("intersection", lambda v: f"x ∩ {set_to_str(v)}"),
    UnionPredicate: _unary("union", lambda v: f"x ∪ {set_to_str(v)}"),
    DifferencePredicate: _unary("difference", lambda v: f"x ∖ {set_to_str(v)}"),
    SymmetricDifferencePredicate: _unary("symmetric_difference", lambda v: f"x △ {set_to_str(v)}"),
    EqualsSetPredicate: _leaf("equals_set", lambda v: f"set(x) = {set_to_str(v)}"),
    IsPartitionOfPredicate: _leaf("is_partition_of", lambda v: f"x partitions {set_to_str(v)}"),
    MultisetSubsetPredicate: _leaf("multiset_subset", lambda v: f"multiset(x) ⊆ {dict(v)}"),
    IsClosePredicate: _leaf(
        "is_close", lambda target, rel_tol, abs_tol: f"x ≈ {target!r}\nrel={rel_tol}, abs={abs_tol}"
    ),
    DictOfPredicate: _dict_of("dict_of"),
    FrozenDictOfPredicate: _dict_of("frozendict_of"),
    Implies: _binary("implies", "=>"),
    IsInstancePredicate: _leaf("instance", lambda klass: f"is_{klass[0].__name__}_p"),
    IsNonePredicate: _leaf("none", "x = None"),
    IsNotNonePredicate: _leaf("not_none", "x ≠ None"),
    IsSamePredicate: _unary("is_same", "is_same"),
    IsSubclassPredicate: _leaf("is_subclass", lambda class_or_tuple: f"subclass of {_subclass_names(class_or_tuple)}"),
    IsRealSubsetPredicate: _leaf("real_subset", lambda v: f"x ⊂ {set_to_str(v)}"),
    IsSubsetPredicate: _leaf("subset", lambda v: f"x ⊆ {set_to_str(v)}"),
    IsRealSupersetPredicate: _leaf("real_superset", lambda v: f"x ⊃ {set_to_str(v)}"),
    IsSupersetPredicate: _leaf("superset", lambda v: f"x ⊇ {set_to_str(v)}"),
    JuxtPredicate: _juxt,
    LazyPredicate: _leaf("lazy", lambda ref: ref),
    LePredicate: _leaf("le", lambda v: f"x ≤ {v}"),
    ListOfPredicate: _unary("list_of", "is_list_of"),
    LtPredicate: _leaf("lt", lambda v: f"x < {v}"),
    MatchPredicate: _many("match", "match"),
    NamedPredicate: _leaf("named", lambda name, *_: name),
    NotInPredicate: _in_set("not_in", "∉"),
    NePredicate: _leaf("ne", lambda v: f"x ≠ {v}"),
    OptionalPredicate: _unary("optional", "?"),
    PlusPredicate: _unary("plus", "+"),
    NotPredicate: _unary("not", "¬"),
    OrPredicate: _binary("or", "∨"),
    ReducePredicate: _leaf("reduce", lambda fn, initial: f"reduce({fn_name(fn)}, {initial!r})"),
    RegexPredicate: _regex,
    RepeatPredicate: _unary("repeat", lambda m, n: f"{{{m},{n}}}"),
    RootPredicate: _leaf("root", "root"),
    SetOfPredicate: _unary("set_of", "is_set_of"),
    FrozenSetOfPredicate: _unary("frozenset_of", "is_frozenset_of"),
    StarPredicate: _unary("star", "*"),
    TeePredicate: _leaf("tee", "tee"),
    ThisPredicate: _leaf("this", "this"),
    TupleOfPredicate: _many("tuple_of", "is_tuple_of"),
    XorPredicate: _binary("xor", "⊻"),
}


def _render_lazy_references(dot: Digraph, node_predicate_mapping: Mapping[str, Predicate[Any]]) -> None:
    def find_in_mapping(lookup: Predicate[Any]) -> str:
        return first(node for node, predicate in node_predicate_mapping.items() if predicate == lookup)

    def add_dashed_line(node: str, lookup: Predicate[Any]) -> None:
        found = find_in_mapping(lookup)
        dot.edge(node, found, style="dashed")

    frame = inspect.currentframe()

    for node, predicate in node_predicate_mapping.items():
        match predicate:
            case LazyPredicate() if reference := find_predicate_by_ref(frame, predicate.ref):
                add_dashed_line(node, reference)
            case RootPredicate():
                add_dashed_line(node, unwrap(find_root_predicate(frame, predicate)))
            case ThisPredicate():
                add_dashed_line(node, unwrap(find_this_predicate(frame, predicate)))


def _render_original(dot: Digraph, predicate: Predicate[Any], node_nr: Iterator[int]) -> Result[None, ValueError]:
    with dot.subgraph(name="cluster_original") as original:
        original.attr(style="filled", color="lightgrey")
        original.attr(label="Original predicate")
        return render(original, predicate, node_nr)


def _render_optimized(dot: Digraph, predicate: Predicate[Any], node_nr: Iterator[int]) -> Result[None, ValueError]:
    optimized_predicate = optimize(predicate)

    with dot.subgraph(name="cluster_optimized") as optimized:
        optimized.attr(style="filled", color="lightgrey")
        optimized.attr(label="Optimized predicate")
        return render(optimized, optimized_predicate, node_nr)
