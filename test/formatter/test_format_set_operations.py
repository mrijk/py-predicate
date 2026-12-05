import pytest

from predicate import (
    difference_p,
    eq_p,
    equals_set_p,
    intersection_p,
    is_empty_p,
    is_partition_of_p,
    multiset_subset_p,
    symmetric_difference_p,
    union_p,
)
from predicate.formatter.format_dot import to_dot
from predicate.formatter.format_json import to_json
from predicate.formatter.from_json import from_json

PREDICATES = [
    intersection_p({1, 2, 3}, is_empty_p),
    union_p({1, 2, 3}, eq_p({1, 2, 3})),
    difference_p({1, 2, 3}, is_empty_p),
    symmetric_difference_p({1, 2, 3}, is_empty_p),
    equals_set_p({1, 2, 3}),
    is_partition_of_p({1, 2, 3}),
    multiset_subset_p("aab"),
]


@pytest.mark.parametrize("predicate", PREDICATES)
def test_set_operations_json_round_trip(predicate):
    assert from_json(to_json(predicate)) == predicate


@pytest.mark.parametrize("predicate", PREDICATES)
def test_set_operations_dot(predicate):
    assert to_dot(predicate)


def test_json_intersection():
    json = to_json(intersection_p({1, 2}, is_empty_p))

    assert json == {"intersection": {"v": [1, 2], "predicate": to_json(is_empty_p)}}


def test_json_multiset_subset():
    assert to_json(multiset_subset_p("aab")) == {"multiset_subset": {"v": ["a", "a", "b"]}}
