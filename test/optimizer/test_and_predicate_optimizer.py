import pytest

from predicate import (
    all_p,
    always_false_p,
    always_true_p,
    eq_p,
    fn_p,
    ge_p,
    in_p,
    is_empty_p,
    not_in_p,
)
from predicate.optimizer.predicate_optimizer import can_optimize, optimize


def test_and_optimize_right_false(p):
    # p & False == False
    predicate = p & always_false_p

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_false_p


def test_and_optimize_right_true(p):
    # p & True == p
    predicate = p & always_true_p

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == p


def test_and_optimize_left_false(p):
    # False & p == False
    predicate = always_false_p & p

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_false_p


def test_and_optimize_left_true(p):
    # True & p == p
    predicate = always_true_p & p

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == p


@pytest.mark.parametrize(
    "left, right, expected, description",
    [
        (always_false_p, always_false_p, always_false_p, "False & False == False"),
        (always_false_p, always_true_p, always_false_p, "False & True == False"),
        (always_true_p, always_false_p, always_false_p, "True & False == False"),
        (always_true_p, always_true_p, always_true_p, "True & True == True"),
    ],
)
def test_and_truth_combinations(left, right, expected, description):
    predicate = left & right

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == expected, description


def test_and_optimize_eq_single_p(p):
    # p == p

    same = p

    assert not can_optimize(same)

    optimized = optimize(same)

    assert optimized == p


def test_and_optimize_eq_multiple_p(p):
    # p & p & p == p

    same = p & p

    assert can_optimize(same)

    optimized = optimize(same)

    assert optimized == p


def test_and_optimize_eq_nested_one(p, q):
    # p & q & p == p & q

    same = p & q & p

    assert can_optimize(same)

    optimized = optimize(same)

    assert optimized == p & q


def test_and_optimize_eq_nested_two(p, q, r):
    # p & q & r & p == p & q & r

    same = p & q & r & p

    assert can_optimize(same)

    optimized = optimize(same)

    assert optimized == p & q & r


def test_and_optimize_eq_complex(p, q, r):
    # p & q & r & p == p & q & r

    predicate = (p & q) & (p & ~q)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_false_p


def test_and_not_optimize_eq(p, q):
    # p & q == p & q

    not_same = p & q

    assert not can_optimize(not_same)

    not_optimized = optimize(not_same)

    assert not_optimized == p & q


def test_and_optimize_not_right(p):
    # p & ~p == False

    same = p & ~p

    assert can_optimize(same)

    optimized = optimize(same)

    assert optimized == always_false_p


def test_and_optimize_not_right_different(p, q):
    not_same = p & ~q

    assert not can_optimize(not_same)

    not_optimized = optimize(not_same)

    assert not_optimized == p & ~q


def test_and_optimize_not_left(p):
    # ~p & p == False

    same = ~p & p

    assert can_optimize(same)

    optimized = optimize(same)

    assert optimized == always_false_p


def test_and_optimize_not_left_different(p, q):
    not_same = ~p & q

    assert not can_optimize(not_same)

    not_optimized = optimize(not_same)

    assert not_optimized == ~p & q


def test_optimize_and_all():
    all_ge_2 = all_p(ge_p(2))
    all_ge_3 = all_p(ge_p(3))

    predicate = all_ge_2 & all_ge_3

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == all_ge_3


def test_optimize_and_all_not():
    ge_2 = ge_p(2)
    all_ge_2 = all_p(ge_2)
    all_lt_2 = all_p(~ge_2)

    predicate = all_ge_2 & all_lt_2

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == is_empty_p

    assert optimized([])


def test_optimize_nested_and():
    p1 = in_p({2, 3, 4})
    p2 = not_in_p({3})

    predicate = always_false_p & p1 & p2

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_false_p


def test_optimize_nested_and_2(p, q):
    predicate = p & (q & ~p)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_false_p


def test_optimize_nested_and_3(p, q, r, s):
    predicate = p & q & r & s & ~p

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_false_p


def test_optimize_nested_and_4(p, q, r):
    predicate = p & (q & r) & ~p

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_false_p


def test_optimize_fn_and_eq_false():
    p = fn_p(lambda x: x * x > 5)
    q = eq_p(2)

    predicate = p & q

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_false_p


def test_optimize_fn_and_eq_true():
    p = fn_p(lambda x: x * x > 5)
    q = eq_p(3)

    predicate = p & q

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == q


def test_optimize_absorption_and_or(p, q):
    # p & (p | q) = p  [absorption]

    predicate = p & (p | q)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == p


def test_optimize_absorption_or_and(p, q):
    # (p | q) & p = p  [absorption, symmetric]

    predicate = (p | q) & p

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == p


def test_optimize_xor_and_left(p, q):
    # (p ^ q) & p = p & ~q

    predicate = (p ^ q) & p

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == p & ~q


def test_optimize_xor_and_right(p, q):
    # (p ^ q) & q = ~p & q

    predicate = (p ^ q) & q

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == ~p & q


def test_optimize_and_xor_left(p, q):
    # p & (p ^ q) = p & ~q  [symmetric]

    predicate = p & (p ^ q)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == p & ~q


def test_optimize_and_xor_right(p, q):
    # q & (p ^ q) = ~p & q  [symmetric]

    predicate = q & (p ^ q)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == ~p & q
