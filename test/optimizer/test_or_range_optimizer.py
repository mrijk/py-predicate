import pytest

from predicate import (
    always_true_p,
    can_optimize,
    eq_p,
    ge_p,
    gt_p,
    in_p,
    le_p,
    lt_p,
    ne_p,
    not_in_p,
    optimize,
)


def test_optimize_ge_or_le_always_true():
    # ge(2) | le(5) = True when lower <= upper

    predicate = ge_p(2) | le_p(5)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_true_p


def test_optimize_ge_or_le_equal_bounds():
    # ge(3) | le(3) = True (every x is either >= 3 or <= 3)

    predicate = ge_p(3) | le_p(3)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_true_p


def test_optimize_le_or_ge_always_true():
    # le(5) | ge(2) = True when lower <= upper (symmetric)

    predicate = le_p(5) | ge_p(2)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_true_p


def test_optimize_ge_or_le_not_always_true():
    # ge(5) | le(2) is NOT always true (e.g. x=3 fails both)

    predicate = ge_p(5) | le_p(2)

    assert not can_optimize(predicate)


def test_optimize_eq_or_gt():
    # eq(5) | gt(5) = ge(5)

    predicate = eq_p(5) | gt_p(5)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == ge_p(5)


def test_optimize_gt_or_eq():
    # gt(5) | eq(5) = ge(5)

    predicate = gt_p(5) | eq_p(5)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == ge_p(5)


def test_optimize_eq_or_lt():
    # eq(5) | lt(5) = le(5)

    predicate = eq_p(5) | lt_p(5)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == le_p(5)


def test_optimize_lt_or_eq():
    # lt(5) | eq(5) = le(5)

    predicate = lt_p(5) | eq_p(5)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == le_p(5)


def test_optimize_le_or_ge_equal_bounds():
    # le(3) | ge(3) = True (every x is either <= 3 or >= 3)

    predicate = le_p(3) | ge_p(3)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_true_p


@pytest.mark.parametrize(
    "predicate",
    [
        ne_p(0) | ge_p(0),
        le_p(0) | ne_p(0),
        not_in_p([0]) | ge_p(0),
        not_in_p([1, 2]) | ge_p(1),
        ne_p(3) | in_p([3, 4]),
    ],
)
def test_or_not_equal_and_other_side_holds_at_the_value(predicate):
    # ne(v) is false only at v, so ne(v) | p is always true when p holds at v
    assert optimize(predicate) == always_true_p


@pytest.mark.parametrize(
    "predicate",
    [
        not_in_p([1, 0]) | ge_p(1),  # 0 is neither
        ne_p(0) | eq_p("a"),  # can't be told for a str
    ],
)
def test_or_not_equal_and_other_side_fails_at_the_value(predicate):
    assert optimize(predicate) != always_true_p


def test_or_overlapping_ranges_is_always_true():
    assert optimize(gt_p(-1) | lt_p(0)) == always_true_p
    assert optimize(lt_p(0) | gt_p(-1)) == always_true_p
    assert optimize(ge_p(0) | lt_p(0)) == always_true_p
    assert optimize(gt_p(0) | le_p(0)) == always_true_p


def test_or_touching_or_gapped_ranges_not_always_true():
    assert optimize(gt_p(0) | lt_p(0)) == gt_p(0) | lt_p(0)
    assert optimize(gt_p(5) | lt_p(0)) == gt_p(5) | lt_p(0)
