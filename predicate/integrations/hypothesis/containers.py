"""Strategies for lengths, counts, keys, values, items and dicts: the predicates over sized and mapping values."""

import builtins
from collections.abc import Hashable, Iterable, Mapping, Sequence, Sized
from typing import Any

from hypothesis import strategies as st
from hypothesis.strategies import SearchStrategy

from predicate.count_predicate import CountPredicate
from predicate.dict_of_predicate import DictOfPredicate
from predicate.frozendict_of_predicate import FrozenDictOfPredicate
from predicate.has_key_predicate import HasKeyPredicate
from predicate.has_length_predicate import HasLengthPredicate
from predicate.integrations.hypothesis.helpers import Recurse, satisfying
from predicate.items_predicate import ItemsPredicate
from predicate.keys_predicate import KeysPredicate
from predicate.negate import negate
from predicate.predicate import Predicate
from predicate.values_predicate import ValuesPredicate

# ponytail: longer lengths aren't generated, raise it if a has_length_p needs them
_MAX_LENGTH = 100

_scalars: SearchStrategy[int | str | None] = st.integers() | st.text() | st.none()


def _lengths(length_p: Predicate[int], maximum: int = _MAX_LENGTH) -> SearchStrategy[int]:
    # sampled_from checks the whole range for a filter, so even a narrow length_p can't fail a health check
    return st.sampled_from(range(maximum + 1)).filter(length_p)


def _exactly[T](elements: SearchStrategy[T], n: int) -> SearchStrategy[list[T]]:
    return st.lists(elements, min_size=n, max_size=n)


def _of_size(n: int) -> dict[type, SearchStrategy[Sized]]:
    ints = st.integers()
    return {
        str: st.text(min_size=n, max_size=n),
        bytes: st.binary(min_size=n, max_size=n),
        list: _exactly(ints, n),
        tuple: _exactly(ints, n).map(tuple),
        set: st.sets(ints, min_size=n, max_size=n),
        frozenset: st.frozensets(ints, min_size=n, max_size=n),
        dict: st.dictionaries(ints, ints, min_size=n, max_size=n),
    }


def from_sized_of(length_p: Predicate[int], klasses: Iterable[type]) -> SearchStrategy[Sized] | None:
    """Return a strategy of sized builtin values (str, list, dict, ...) whose length satisfies length_p.

    Returns None if none of klasses is one of them; other types are skipped, so the caller still filters on the type.
    """
    wanted = [klass for klass in klasses if klass in _of_size(0)]
    if not wanted:
        return None
    return _lengths(length_p).flatmap(lambda n: st.one_of(*(_of_size(n)[klass] for klass in wanted)))


def from_sized(predicate: Predicate[Any], recurse: Recurse) -> SearchStrategy[Sized] | None:
    return satisfying(_construct_sized(predicate, recurse), predicate)


def _construct_sized(predicate: Predicate[Any], recurse: Recurse) -> SearchStrategy[Sized] | None:
    match predicate:
        case HasLengthPredicate(length_p):
            return _lengths(length_p).flatmap(lambda n: _exactly(st.integers(), n))
        case CountPredicate(inner, length_p):
            return _from_count(inner, length_p, recurse)
        case HasKeyPredicate(key_p):
            return recurse(key_p).flatmap(_dicts_with_key)
        case _:
            return None


def from_mapping_view(predicate: Predicate[Any], recurse: Recurse) -> SearchStrategy[Mapping[Any, Any]] | None:
    """Dicts built from what the inner predicate generates for their keys, values or items; verified afterwards."""
    return satisfying(_construct_mapping_view(predicate, recurse), predicate)


def _construct_mapping_view(predicate: Predicate[Any], recurse: Recurse) -> SearchStrategy[Mapping[Any, Any]] | None:
    match predicate:
        case KeysPredicate(inner):
            return recurse(inner).flatmap(_dicts_with_keys)
        case ValuesPredicate(inner):
            return recurse(inner).flatmap(_dicts_with_values)
        case ItemsPredicate(inner):
            return recurse(inner).map(_dict_of_pairs)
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


def _from_count(inner: Predicate[Any], length_p: Predicate[int], recurse: Recurse) -> SearchStrategy[list[Any]]:
    """Return a shuffled list with n elements matching inner, for an n that satisfies length_p, plus other elements."""
    counts = _lengths(length_p, _MAX_COUNT)
    fillers = st.lists(recurse(negate(inner)), max_size=_MAX_COUNT)
    matching = counts.flatmap(lambda n: _exactly(recurse(inner), n))
    return st.tuples(matching, fillers).flatmap(lambda parts: st.permutations([*parts[0], *parts[1]]))


def _dicts_with_key(key: Any) -> SearchStrategy[dict[Any, int | str | None]]:
    # The other keys have the type of key: key_p is applied to every key, and may raise for another type
    others = st.dictionaries(st.from_type(type(key)), _scalars)
    return st.builds(_with_key, others, st.just(key), _scalars)


def _with_key[K, V](extra: Mapping[K, V], key: K, value: V) -> dict[K, V]:
    return {**extra, key: value}


def from_dict_of(
    predicate: DictOfPredicate, pairs: Sequence[tuple[Predicate[Any], Predicate[Any]]], recurse: Recurse
) -> SearchStrategy[Mapping[Any, Any]]:
    """Merge one small dict per (key, value) pair; the filter drops empty dicts and key/value clashes."""
    parts = [st.dictionaries(recurse(key_p), recurse(value_p)) for key_p, value_p in pairs]
    return st.tuples(*parts).map(lambda ds: {k: v for d in ds for k, v in d.items()}).filter(predicate)


def from_frozendict_of(
    predicate: FrozenDictOfPredicate, pairs: Sequence[tuple[Predicate[Any], Predicate[Any]]], recurse: Recurse
) -> SearchStrategy[Mapping[Any, Any]]:
    # frozendict is only a builtin from Python 3.15; before that is_frozendict_p is never true
    if (frozendict := getattr(builtins, "frozendict", None)) is None:
        return st.nothing()
    return from_dict_of(predicate.dict_of_predicate, pairs, recurse).map(frozendict).filter(predicate)
