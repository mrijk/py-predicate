from itertools import repeat
from typing import Annotated, Any, Final, Iterable

from more_itertools import first_true, gray_product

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


def truth_table(predicate: Annotated[Predicate[Any], _logical_tree_p]) -> Iterable[tuple[Any, ...]]:
    """Generate a truth table."""
    named_predicates = get_named_predicates(predicate)

    tuples = repeat((False, True), len(named_predicates))

    combinations = sorted(gray_product(*tuples))

    for combination in combinations:
        values = dict(zip(named_predicates, combination, strict=False))
        yield combination, _execute_predicate(predicate, values=values)


def get_named_predicates(predicate: Annotated[Predicate[Any], _logical_tree_p]) -> list[str]:
    """Return the names used in the predicate."""
    nodes = list(walk(predicate))

    if not_allowed := first_true(nodes, pred=~_logical_nodes_p):
        raise ValueError(f"Type not allowed: {not_allowed}")

    return sorted({node.name for node in nodes if isinstance(node, NamedPredicate)})


def _execute_predicate(predicate: Predicate[Any], values: dict[str, Any]) -> bool:
    set_named_values(predicate, values)

    dummy = False
    return predicate(dummy)


def set_named_values(predicate: Annotated[Predicate[Any], _logical_tree_p], values: dict[str, Any]) -> None:
    """Set the named predicate values."""
    match predicate:
        case AndPredicate(left, right) | OrPredicate(left, right) | XorPredicate(left, right) | Implies(left, right):
            set_named_values(left, values)
            set_named_values(right, values)
        case NotPredicate(not_predicate):
            set_named_values(not_predicate, values)
        case NamedPredicate() as named:
            named.v = values[named.name]
        case AlwaysFalsePredicate() | AlwaysTruePredicate():
            pass
        case _:
            raise ValueError(f"Type not allowed: {predicate}")
