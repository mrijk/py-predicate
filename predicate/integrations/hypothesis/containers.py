"""Strategies for lengths, counts, keys, values, items and dicts: the predicates over sized and mapping values."""

import builtins
from collections.abc import Hashable, Iterable, Mapping, Sequence
from typing import Any

from hypothesis import strategies as st
from hypothesis.strategies import SearchStrategy

from predicate.count_predicate import CountPredicate
from predicate.dict_of_predicate import DictOfPredicate
from predicate.frozendict_of_predicate import FrozenDictOfPredicate
from predicate.has_key_predicate import HasKeyPredicate
from predicate.has_length_predicate import HasLengthPredicate
from predicate.integrations.hypothesis.helpers import sampled_from
from predicate.items_predicate import ItemsPredicate
from predicate.keys_predicate import KeysPredicate
from predicate.negate import negate
from predicate.predicate import Predicate
from predicate.values_predicate import ValuesPredicate


def _from_predicate(predicate: Predicate[Any]) -> SearchStrategy[Any]:
    from predicate.integrations.hypothesis.strategies import from_predicate  # circular import

    return from_predicate(predicate)


# ponytail: longer lengths aren't generated, raise it if a has_length_p needs them
_MAX_LENGTH = 100

_scalars: SearchStrategy[int | str | None] = st.integers() | st.text() | st.none()


def _lengths(length_p: Predicate[int]) -> SearchStrategy[int]:
    # sampled_from checks the whole range for a filter, so even a narrow length_p can't fail a health check
    return st.sampled_from(range(_MAX_LENGTH + 1)).filter(length_p)


def _of_size(n: int) -> dict[type, SearchStrategy[Any]]:
    ints = st.integers()
    return {
        str: st.text(min_size=n, max_size=n),
        bytes: st.binary(min_size=n, max_size=n),
        list: st.lists(ints, min_size=n, max_size=n),
        tuple: st.lists(ints, min_size=n, max_size=n).map(tuple),
        set: st.sets(ints, min_size=n, max_size=n),
        frozenset: st.frozensets(ints, min_size=n, max_size=n),
        dict: st.dictionaries(ints, ints, min_size=n, max_size=n),
    }


def from_sized_of(length_p: Predicate[int], klasses: Iterable[type]) -> SearchStrategy[Any] | None:
    """Return a strategy of sized builtin values (str, list, dict, ...) whose length satisfies length_p.

    Returns None if none of klasses is one of them; other types are skipped, so the caller still filters on the type.
    """
    wanted = [klass for klass in klasses if klass in _of_size(0)]
    if not wanted:
        return None
    return _lengths(length_p).flatmap(lambda n: st.one_of(*(_of_size(n)[klass] for klass in wanted)))


def from_sized(predicate: Predicate[Any]) -> SearchStrategy[Any] | None:
    match predicate:
        case HasLengthPredicate(length_p):
            return _lengths(length_p).flatmap(lambda n: st.lists(st.integers(), min_size=n, max_size=n))
        case CountPredicate(inner, length_p):
            return _from_count(inner, length_p).filter(predicate)
        case HasKeyPredicate(key_p):
            return _from_predicate(key_p).flatmap(_dicts_with_key).filter(predicate)
        case _:
            return None


def from_mapping_view(predicate: Predicate[Any]) -> SearchStrategy[Any] | None:
    """Dicts built from what the inner predicate generates for their keys, values or items; verified afterwards."""
    match predicate:
        case KeysPredicate(inner):
            return _from_predicate(inner).flatmap(_dicts_with_keys).filter(predicate)
        case ValuesPredicate(inner):
            return _from_predicate(inner).flatmap(_dicts_with_values).filter(predicate)
        case ItemsPredicate(inner):
            return _from_predicate(inner).map(_dict_of_pairs).filter(predicate)
        case _:
            return None


def _dicts_with_keys(keys: Any) -> SearchStrategy[dict[Hashable, int | str | None]]:
    usable = isinstance(keys, Iterable) and all(isinstance(key, Hashable) for key in keys)
    return st.fixed_dictionaries(dict.fromkeys(keys, _scalars)) if usable else st.nothing()


def _dicts_with_values(values: Any) -> SearchStrategy[dict[int, Any]]:
    return st.just(dict(enumerate(values))) if isinstance(values, Iterable) else st.nothing()


def _dict_of_pairs(items: Any) -> dict[Hashable, Any]:
    # Elements that aren't (key, value) pairs are dropped; the filter on the predicate rejects what that breaks
    pairs = items if isinstance(items, Iterable) else ()
    return {e[0]: e[1] for e in pairs if isinstance(e, tuple) and len(e) == 2 and isinstance(e[0], Hashable)}


# ponytail: counts above this aren't generated, raise it if a count_p needs them
_MAX_COUNT = 10


def _from_count(inner: Predicate[Any], length_p: Predicate[int]) -> SearchStrategy[list[Any]]:
    """Return a shuffled list with n elements matching inner, for an n that satisfies length_p, plus other elements."""
    counts = sampled_from(range(_MAX_COUNT + 1)).filter(length_p)
    fillers = st.lists(_from_predicate(negate(inner)), max_size=_MAX_COUNT)
    matching = counts.flatmap(lambda n: st.lists(_from_predicate(inner), min_size=n, max_size=n))
    return st.tuples(matching, fillers).flatmap(lambda parts: st.permutations([*parts[0], *parts[1]]))


def _dicts_with_key(key: Any) -> SearchStrategy[dict[Any, int | str | None]]:
    # The other keys have the type of key: key_p is applied to every key, and may raise for another type
    others = st.dictionaries(st.from_type(type(key)), _scalars)
    return st.builds(_with_key, others, st.just(key), _scalars)


def _with_key[K, V](extra: Mapping[K, V], key: K, value: V) -> dict[K, V]:
    return {**extra, key: value}


def from_dict_of(
    predicate: DictOfPredicate, pairs: Sequence[tuple[Predicate[Any], Predicate[Any]]]
) -> SearchStrategy[Any]:
    """Merge one small dict per (key, value) pair; the filter drops empty dicts and key/value clashes."""
    parts = [st.dictionaries(_from_predicate(key_p), _from_predicate(value_p)) for key_p, value_p in pairs]
    return st.tuples(*parts).map(lambda ds: {k: v for d in ds for k, v in d.items()}).filter(predicate)


def from_frozendict_of(
    predicate: FrozenDictOfPredicate, pairs: Sequence[tuple[Predicate[Any], Predicate[Any]]]
) -> SearchStrategy[Any]:
    # frozendict is only a builtin from Python 3.15; before that is_frozendict_p is never true
    if (frozendict := getattr(builtins, "frozendict", None)) is None:
        return st.nothing()
    return from_dict_of(predicate.dict_of_predicate, pairs).map(frozendict).filter(predicate)
