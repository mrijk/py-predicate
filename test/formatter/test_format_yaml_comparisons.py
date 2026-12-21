import pytest

from predicate import (
    difference_p,
    eq_p,
    equals_set_p,
    ge_le_p,
    ge_lt_p,
    ge_p,
    gt_le_p,
    gt_lt_p,
    gt_p,
    in_p,
    intersection_p,
    is_close_p,
    is_empty_p,
    is_partition_of_p,
    is_real_subset_p,
    is_real_superset_p,
    is_subset_p,
    is_superset_p,
    le_p,
    lt_p,
    multiset_subset_p,
    ne_p,
    not_in_p,
    symmetric_difference_p,
    to_json,
    union_p,
)


def test_format_yaml_eq(parsed):
    assert parsed(eq_p(5)) == to_json(eq_p(5))


def test_format_yaml_ne(parsed):
    assert parsed(ne_p(13)) == to_json(ne_p(13))


def test_format_yaml_ge(parsed):
    assert parsed(ge_p(2)) == to_json(ge_p(2))


def test_format_yaml_gt(parsed):
    assert parsed(gt_p(2)) == to_json(gt_p(2))


def test_format_yaml_le(parsed):
    assert parsed(le_p(10)) == to_json(le_p(10))


def test_format_yaml_lt(parsed):
    assert parsed(lt_p(10)) == to_json(lt_p(10))


def test_format_yaml_ge_le(parsed):
    assert parsed(ge_le_p(1, 10)) == to_json(ge_le_p(1, 10))


def test_format_yaml_ge_lt(parsed):
    assert parsed(ge_lt_p(1, 10)) == to_json(ge_lt_p(1, 10))


def test_format_yaml_gt_le(parsed):
    assert parsed(gt_le_p(1, 10)) == to_json(gt_le_p(1, 10))


def test_format_yaml_gt_lt(parsed):
    assert parsed(gt_lt_p(1, 10)) == to_json(gt_lt_p(1, 10))


def test_format_yaml_is_subset(parsed):
    assert parsed(is_subset_p({1, 2, 3})) == to_json(is_subset_p({1, 2, 3}))


@pytest.mark.parametrize(
    "predicate",
    [
        intersection_p({1, 2, 3}, is_empty_p),
        union_p({1, 2, 3}, is_empty_p),
        difference_p({1, 2, 3}, is_empty_p),
        symmetric_difference_p({1, 2, 3}, is_empty_p),
        equals_set_p({1, 2, 3}),
        is_partition_of_p({1, 2, 3}),
        multiset_subset_p("aab"),
    ],
)
def test_format_yaml_set_operations(predicate, parsed):
    assert parsed(predicate) == to_json(predicate)


def test_format_yaml_is_real_subset(parsed):
    assert parsed(is_real_subset_p({1, 2, 3})) == to_json(is_real_subset_p({1, 2, 3}))


def test_format_yaml_is_superset(parsed):
    assert parsed(is_superset_p({1, 2, 3})) == to_json(is_superset_p({1, 2, 3}))


def test_format_yaml_is_real_superset(parsed):
    assert parsed(is_real_superset_p({1, 2, 3})) == to_json(is_real_superset_p({1, 2, 3}))


def test_format_yaml_in(parsed):
    assert parsed(in_p([1, 2, 3])) == to_json(in_p([1, 2, 3]))


def test_format_yaml_not_in(parsed):
    assert parsed(not_in_p([1, 2, 3])) == to_json(not_in_p([1, 2, 3]))


def test_format_yaml_is_close(parsed):
    predicate = is_close_p(1.0, rel_tol=1e-9, abs_tol=0.0)
    assert parsed(predicate) == to_json(predicate)
