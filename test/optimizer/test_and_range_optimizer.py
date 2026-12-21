import pytest
from helpers import is_eq_p

from predicate import (
    always_false_p,
    eq_p,
    ge_le_p,
    ge_lt_p,
    ge_p,
    gt_le_p,
    gt_lt_p,
    gt_p,
    in_p,
    le_p,
    lt_p,
    ne_p,
)
from predicate.optimizer.predicate_optimizer import can_optimize, optimize


def test_optimize_eq_v1_eq_v2():
    # x == v1 & x == v2 & v1 != v2 => False
    p1 = eq_p(2)
    p2 = eq_p(3)

    predicate = p1 & p2

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_false_p


def test_optimize_eq_v1_eq_v1():
    # x == v1 & x == v1 => x == v1
    p1 = eq_p(2)
    p2 = eq_p(2)

    predicate = p1 & p2

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == p1


def test_optimize_eq_v1_ge_v1():
    # x = v & x >= v => x = v
    p1 = eq_p(2)
    p2 = ge_p(2)

    predicate = p1 & p2

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert is_eq_p(optimized)
    assert optimized == p1


def test_optimize_eq_v1_ge_v2():
    # x = v & x >= w & w > v => False
    p1 = eq_p(2)
    p2 = ge_p(1)

    predicate = p1 & p2

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == p1


def test_optimize_le_v1_le_v2():
    # le(v1) & le(v2) == le(min(v1, v2))
    predicate = le_p(5) & le_p(2)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == le_p(2)


def test_optimize_lt_v1_lt_v2():
    # lt(v1) & lt(v2) == lt(min(v1, v2))
    predicate = lt_p(5) & lt_p(2)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == lt_p(2)


def test_optimize_ge_v1_le_v2():
    ge_2 = ge_p(2)
    le_3 = le_p(3)

    predicate = ge_2 & le_3

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == ge_le_p(lower=2, upper=3)


def test_optimize_ge_v1_le_v2_v1_is_v2():
    ge_2 = ge_p(2)
    le_2 = le_p(2)

    predicate = ge_2 & le_2

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == eq_p(2)


def test_optimize_ge_v1_le_v2_v1_ge_v2():
    ge_3 = ge_p(3)
    le_2 = le_p(2)

    predicate = ge_3 & le_2

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_false_p


def test_optimize_ge_v1_lt_v2():
    ge_2 = ge_p(2)
    lt_3 = lt_p(3)

    predicate = ge_2 & lt_3

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == ge_lt_p(lower=2, upper=3)


def test_optimize_ge_v1_lt_v2_v1_is_v2():
    ge_2 = ge_p(2)
    lt_2 = lt_p(2)

    predicate = ge_2 & lt_2

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_false_p


def test_optimize_ge_v1_lt_v2_v1_ge_v2():
    ge_3 = ge_p(3)
    lt_2 = lt_p(2)

    predicate = ge_3 & lt_2

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_false_p


def test_optimize_gt_v1_le_v2():
    gt_2 = gt_p(2)
    le_3 = le_p(3)

    predicate = gt_2 & le_3

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == gt_le_p(lower=2, upper=3)


def test_optimize_gt_v1_le_v2_v1_is_v2():
    gt_2 = gt_p(2)
    le_2 = le_p(2)

    predicate = gt_2 & le_2

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_false_p


def test_optimize_gt_v1_le_v2_v1_ge_v2():
    gt_3 = gt_p(3)
    le_2 = le_p(2)

    predicate = gt_3 & le_2

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_false_p


def test_optimize_gt_v1_lt_v2():
    gt_2 = gt_p(2)
    lt_3 = lt_p(3)

    predicate = gt_2 & lt_3

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == gt_lt_p(lower=2, upper=3)


def test_optimize_gt_v1_lt_v2_v1_is_v2():
    gt_2 = gt_p(2)
    lt_2 = lt_p(2)

    predicate = gt_2 & lt_2

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_false_p


def test_optimize_gt_v1_lt_v2_v1_ge_v2():
    gt_3 = gt_p(3)
    lt_2 = lt_p(2)

    predicate = gt_3 & lt_2

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_false_p


def test_optimize_ge_and_lt_false():
    ge_4 = ge_p(4)
    lt_4 = lt_p(4)

    predicate = ge_4 & lt_4

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_false_p


def test_optimize_ne_and_gt():
    # ne(5) & gt(5) = gt(5)  [gt implies ne]

    predicate = ne_p(5) & gt_p(5)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == gt_p(5)


def test_optimize_gt_and_ne():
    # gt(5) & ne(5) = gt(5)  [gt implies ne, symmetric]

    predicate = gt_p(5) & ne_p(5)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == gt_p(5)


def test_optimize_ne_and_lt():
    # ne(5) & lt(5) = lt(5)  [lt implies ne]

    predicate = ne_p(5) & lt_p(5)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == lt_p(5)


def test_optimize_lt_and_ne():
    # lt(5) & ne(5) = lt(5)  [lt implies ne, symmetric]

    predicate = lt_p(5) & ne_p(5)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == lt_p(5)


def test_optimize_le_ge_reversed():
    # le(v2) & ge(v1) => ge_le(v1, v2)  — reversed operand order

    assert optimize(le_p(3) & ge_p(1)) == ge_le_p(lower=1, upper=3)


def test_optimize_le_gt_reversed():
    # le(v2) & gt(v1) => gt_le(v1, v2)  — reversed operand order

    assert optimize(le_p(3) & gt_p(1)) == gt_le_p(lower=1, upper=3)


def test_optimize_lt_ge_reversed():
    # lt(v2) & ge(v1) => ge_lt(v1, v2)  — reversed operand order

    assert optimize(lt_p(3) & ge_p(1)) == ge_lt_p(lower=1, upper=3)


def test_optimize_lt_gt_reversed():
    # lt(v2) & gt(v1) => gt_lt(v1, v2)  — reversed operand order

    assert optimize(lt_p(3) & gt_p(1)) == gt_lt_p(lower=1, upper=3)


def test_optimize_le_and_ge_equal():
    # le(v) & ge(v) => eq(v) — reversed operand order, equal bounds

    assert optimize(le_p(2) & ge_p(2)) == eq_p(2)


@pytest.mark.parametrize(
    "predicate",
    [
        eq_p(1) & gt_p(5),
        gt_p(5) & eq_p(1),
        in_p([1, 2]) & gt_p(5),
        lt_p(0) & in_p([1, 2]),
    ],
)
def test_and_equal_and_other_side_fails_at_the_value(predicate):
    # eq(v) is only true at v, so eq(v) & p is always false when p fails at v
    assert optimize(predicate) == always_false_p


def test_and_in_and_other_side_holds_at_some_value():
    predicate = in_p([1, 9]) & gt_p(5)

    assert optimize(predicate) != always_false_p


def test_and_disjoint_ranges_is_always_false():
    assert optimize(lt_p(0) & gt_p(5)) == always_false_p
    assert optimize(gt_p(5) & lt_p(0)) == always_false_p
    assert optimize(lt_p(0) & ge_p(0)) == always_false_p
    assert optimize(le_p(0) & gt_p(0)) == always_false_p
    assert optimize(ge_p(5) & le_p(0)) == always_false_p


def test_and_touching_ranges_not_always_false():
    assert optimize(ge_p(0) & le_p(0)) == eq_p(0)


def test_and_ne_excludes_the_bound():
    assert optimize(ne_p(0) & le_p(0)) == lt_p(0)
    assert optimize(le_p(0) & ne_p(0)) == lt_p(0)
    assert optimize(ne_p(0) & ge_p(0)) == gt_p(0)
    assert optimize(ne_p(1) & le_p(0)) == le_p(0)  # ne(1) is implied by le(0): not an excluded bound
    assert optimize(ne_p(-1) & le_p(0)) == ne_p(-1) & le_p(0)


def test_and_not_of_excluded_bound_with_the_bound_is_always_false():
    assert optimize(~(ne_p(0) & le_p(0)) & lt_p(0)) == always_false_p
