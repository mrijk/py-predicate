from collections.abc import Hashable, Iterator, Mapping
from dataclasses import dataclass
from typing import Any, override

from predicate.eq_predicate import eq_p
from predicate.has_path_predicate import has_path_p
from predicate.predicate import Explanation, Predicate
from predicate.set_predicates import is_subset_p, is_superset_p


@dataclass
class ItemsPredicate[T](Predicate[T]):
    """A predicate class that applies a predicate to the items of a mapping, e.g. items_p(is_superset_p({("a", 1)}))."""

    predicate: Predicate[Any]

    @override
    def __call__(self, v: Any) -> bool:
        return isinstance(v, Mapping) and self.predicate(v.items())

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield self.predicate

    @override
    def __repr__(self) -> str:
        return f"items_p({self.predicate!r})"

    @override
    def explain_failure(self, v: Any) -> Explanation:
        if not isinstance(v, Mapping):
            return {"reason": f"{v} is not an instance of a Mapping"}
        return {"reason": f"Items {list(v.items())} do not satisfy {self.predicate!r}"}


def items_p[T](predicate: Predicate[Any]) -> ItemsPredicate[T]:
    """Return True if the items of a mapping, as (key, value) pairs, satisfy the predicate, otherwise False."""
    return ItemsPredicate(predicate=predicate)


def has_item_p(key: Hashable, value_p: Predicate[Any]) -> Predicate[Any]:
    """Return True if the mapping has the key and its value satisfies value_p."""
    return has_path_p(eq_p(key), value_p)


def has_items_p(mapping: Mapping[Any, Any]) -> ItemsPredicate[Any]:
    """Return True if the mapping contains all the key-value pairs of the given mapping. Values must be hashable."""
    return items_p(is_superset_p(set(mapping.items())))


def is_super_dict_of_p(other: Mapping[Any, Any]) -> ItemsPredicate[Any]:
    """Return True if the mapping contains all items of other, the dict version of is_superset_p."""
    return has_items_p(other)


def is_sub_dict_of_p(other: Mapping[Any, Any]) -> ItemsPredicate[Any]:
    """Return True if all items of the mapping are in other, the dict version of is_subset_p."""
    return items_p(is_subset_p(set(other.items())))
