from predicate import (
    eq_p,
    ge_le_p,
    ge_lt_p,
    ge_p,
    gt_le_p,
    gt_lt_p,
    gt_p,
    in_p,
    intersects_p,
    is_real_subset_p,
    is_real_superset_p,
    is_subset_p,
    is_superset_p,
    le_p,
    lt_p,
    ne_p,
    not_in_p,
    to_json,
)


def test_format_json_ne():
    predicate = ne_p(13)

    json = to_json(predicate)

    assert json == {"ne": {"v": 13}}


def test_format_json_eq():
    predicate = eq_p(5)

    json = to_json(predicate)

    assert json == {"eq": {"v": 5}}


def test_format_json_ge():
    predicate = ge_p(2)

    json = to_json(predicate)

    assert json == {"ge": {"v": 2}}


def test_format_json_gt():
    predicate = gt_p(2)

    json = to_json(predicate)

    assert json == {"gt": {"v": 2}}


def test_format_json_le():
    predicate = le_p(10)

    json = to_json(predicate)

    assert json == {"le": {"v": 10}}


def test_format_json_lt():
    predicate = lt_p(10)

    json = to_json(predicate)

    assert json == {"lt": {"v": 10}}


def test_format_json_ge_le():
    predicate = ge_le_p(1, 10)

    json = to_json(predicate)

    assert json == {"ge_le": {"lower": 1, "upper": 10}}


def test_format_json_ge_lt():
    predicate = ge_lt_p(1, 10)

    json = to_json(predicate)

    assert json == {"ge_lt": {"lower": 1, "upper": 10}}


def test_format_json_gt_le():
    predicate = gt_le_p(1, 10)

    json = to_json(predicate)

    assert json == {"gt_le": {"lower": 1, "upper": 10}}


def test_format_json_gt_lt():
    predicate = gt_lt_p(1, 10)

    json = to_json(predicate)

    assert json == {"gt_lt": {"lower": 1, "upper": 10}}


def test_format_json_is_subset():
    predicate = is_subset_p({1, 2, 3})

    json = to_json(predicate)

    assert json == {"is_subset": {"v": sorted([1, 2, 3])}}


def test_format_json_is_real_subset():
    predicate = is_real_subset_p({1, 2, 3})

    json = to_json(predicate)

    assert json == {"is_real_subset": {"v": sorted([1, 2, 3])}}


def test_format_json_is_superset():
    predicate = is_superset_p({1, 2, 3})

    json = to_json(predicate)

    assert json == {"is_superset": {"v": sorted([1, 2, 3])}}


def test_format_json_is_real_superset():
    predicate = is_real_superset_p({1, 2, 3})

    json = to_json(predicate)

    assert json == {"is_real_superset": {"v": sorted([1, 2, 3])}}


def test_format_json_intersects():
    predicate = intersects_p({1, 2, 3})

    json = to_json(predicate)

    assert json == {"intersects": {"v": sorted([1, 2, 3])}}


def test_format_json_in():
    predicate = in_p([1, 2, 3])

    json = to_json(predicate)

    assert json == {"in": {"v": [1, 2, 3]}}


def test_format_json_not_in():
    predicate = not_in_p([1, 2, 3])

    json = to_json(predicate)

    assert json == {"not_in": {"v": [1, 2, 3]}}
