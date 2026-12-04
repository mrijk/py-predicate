from collections.abc import Hashable, Iterator, Mapping
from dataclasses import dataclass
from typing import Any, override

from predicate.eq_predicate import eq_p
from predicate.predicate import Explanation, Predicate
from predicate.set_predicates import intersects_p, is_subset_p, is_superset_p


@dataclass
class KeysPredicate[T](Predicate[T]):
    """A predicate class that applies a predicate to the keys of a mapping, e.g. keys_p(is_subset_p({"a"}))."""

    predicate: Predicate[Any]

    @override
    def __call__(self, v: Any) -> bool:
        return isinstance(v, Mapping) and self.predicate(v.keys())

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield self.predicate

    @override
    def __repr__(self) -> str:
        return f"keys_p({self.predicate!r})"

    @override
    def explain_failure(self, v: Any) -> Explanation:
        if not isinstance(v, Mapping):
            return {"reason": f"{v} is not an instance of a Mapping"}
        return {"reason": f"Keys {list(v.keys())} do not satisfy {self.predicate!r}"}


def keys_p[T](predicate: Predicate[Any]) -> KeysPredicate[T]:
    """Return True if the keys of a mapping satisfy the predicate, otherwise False."""
    return KeysPredicate(predicate=predicate)


def has_keys_p(*keys: Hashable) -> KeysPredicate[Any]:
    """Return True if the mapping contains all the given keys (and possibly more)."""
    return keys_p(is_superset_p(set(keys)))


def has_any_key_p(*keys: Hashable) -> KeysPredicate[Any]:
    """Return True if the mapping contains at least one of the given keys."""
    return keys_p(intersects_p(set(keys)))


def only_keys_p(*keys: Hashable) -> KeysPredicate[Any]:
    """Return True if the mapping contains no keys other than the given ones."""
    return keys_p(is_subset_p(set(keys)))


def required_keys_p(*keys: Hashable, optional: tuple[Hashable, ...] = ()) -> KeysPredicate[Any]:
    """Return True if the mapping has all required keys and no keys beyond required and optional (TypedDict model)."""
    return keys_p(is_superset_p(set(keys)) & is_subset_p({*keys, *optional}))


def optional_keys_p(*keys: Hashable, required: tuple[Hashable, ...] = ()) -> KeysPredicate[Any]:
    """Return required_keys_p with the optional keys as the positional arguments."""
    return required_keys_p(*required, optional=keys)


def same_keys_as_p(other: Mapping[Any, Any]) -> KeysPredicate[Any]:
    """Return True if the mapping has exactly the keys that other has now (a snapshot)."""
    return keys_p(eq_p(set(other)))
