from collections.abc import Iterable, Mapping
from functools import partial
from itertools import repeat
from typing import Annotated, Any, Final

from more_itertools import gray_product

from predicate.all_nodes_predicate import all_nodes_p
from predicate.always_false_predicate import AlwaysFalsePredicate
from predicate.always_true_predicate import AlwaysTruePredicate
from predicate.and_predicate import AndPredicate
from predicate.implies import Implies
from predicate.is_instance_predicate import is_instance_p
from predicate.named_predicate import NamedPredicate
from predicate.not_predicate import NotPredicate
from predicate.or_predicate import OrPredicate
from predicate.predicate import Predicate
from predicate.predicate_tree import walk
from predicate.result import Error, Ok, Result, sequence, unwrap
from predicate.xor_predicate import XorPredicate

# The nodes a truth table supports: named predicates combined by logical operators
_logical_nodes_p: Final = is_instance_p(
    AlwaysFalsePredicate,
    AlwaysTruePredicate,
    AndPredicate,
    Implies,
    NamedPredicate,
    NotPredicate,
    OrPredicate,
    XorPredicate,
)

_logical_tree_p: Final = all_nodes_p(_logical_nodes_p)


def truth_table(predicate: Annotated[Predicate[Any], _logical_tree_p]) -> Iterable[tuple[tuple[bool, ...], bool]]:
    """Generate a truth table."""
    named_predicates = get_named_predicates(predicate)

    tuples = repeat((False, True), len(named_predicates))

    combinations = sorted(gray_product(*tuples))

    for combination in combinations:
        values = dict(zip(named_predicates, combination, strict=False))
        yield combination, _execute_predicate(predicate, values=values)


def _check_node(node: Predicate[Any]) -> Result[Predicate[Any], ValueError]:
    return Ok(node) if _logical_nodes_p(node) else Error(ValueError(f"Type not allowed: {node}"))


def _logical_nodes(predicate: Annotated[Predicate[Any], _logical_tree_p]) -> Result[list[Predicate[Any]], ValueError]:
    """Return the nodes of the predicate, or an Error for the first one a truth table doesn't support."""
    return sequence(map(_check_node, walk(predicate)))


def get_named_predicates(predicate: Annotated[Predicate[Any], _logical_tree_p]) -> list[str]:
    """Return the names used in the predicate."""
    return sorted({node.name for node in unwrap(_logical_nodes(predicate)) if isinstance(node, NamedPredicate)})


def _execute_predicate(predicate: Predicate[Any], values: Mapping[str, bool]) -> bool:
    unwrap(set_named_values(predicate, values))

    dummy = False
    return predicate(dummy)


def _set_values(nodes: Iterable[Predicate[Any]], values: Mapping[str, bool]) -> None:
    for node in nodes:
        if isinstance(node, NamedPredicate):
            node.v = values[node.name]


def set_named_values(
    predicate: Annotated[Predicate[Any], _logical_tree_p], values: Mapping[str, bool]
) -> Result[None, ValueError]:
    """Set the named predicate values; an Error if the predicate has a node a truth table doesn't support."""
    return _logical_nodes(predicate).map(partial(_set_values, values=values))
