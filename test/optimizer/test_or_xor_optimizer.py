import pytest

from predicate import (
    always_true_p,
    can_optimize,
    ge_p,
    gt_p,
    lt_p,
    ne_p,
    not_in_p,
    optimize,
)


def test_optimize_to_xor_left(p, q):
    # (~p & q) | (p & ~q) == p ^ q

    predicate = (~p & q) | (p & ~q)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == p ^ q


def test_optimize_to_xor_right(p, q):
    # (p & ~q) | (~p & q) == p ^ q

    predicate = (p & ~q) | (~p & q)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == p ^ q


def test_or_no_xor_left(p, q, r):
    # (~p & q) | (p & ~r): looks like xor pattern but r != q, should NOT simplify to p ^ q

    predicate = (~p & q) | (p & ~r)

    assert not can_optimize(predicate)


def test_or_no_xor_right(p, q, r):
    # (p & ~q) | (~r & q): looks like xor pattern but r != p, should NOT simplify to p ^ q

    predicate = (p & ~q) | (~r & q)

    assert not can_optimize(predicate)


def test_or_xor_with_left_operand(p, q):
    # (p ^ q) | p == p | q
    predicate = (p ^ q) | p

    assert can_optimize(predicate)
    assert optimize(predicate) == p | q


def test_or_xor_with_right_operand(p, q):
    # (p ^ q) | q == p | q
    predicate = (p ^ q) | q

    assert can_optimize(predicate)
    assert optimize(predicate) == p | q


def test_or_operand_with_xor_on_the_right(p, q):
    # p | (p ^ q) == p | q, and q | (p ^ q) == p | q
    assert optimize(p | (p ^ q)) == p | q
    assert optimize(q | (p ^ q)) == p | q


def test_or_xor_with_other_predicate_not_optimized(p, q, r):
    # (p ^ q) | r has nothing in common
    assert not can_optimize((p ^ q) | r)


@pytest.mark.parametrize(
    "predicate",
    [
        ge_p(0) ^ ne_p(0) | ge_p(0),
        ge_p(0) | (ge_p(0) ^ ne_p(0)),
        (ge_p(0) ^ ne_p(0)) | ne_p(0),
        ge_p(0) ^ not_in_p([0]) | ge_p(0),
        gt_p(1) ^ lt_p(5) | gt_p(1),
    ],
)
def test_or_xor_with_operand_chains_into_tautology(predicate):
    # (p ^ q) | p == p | q, which is always true for these
    assert optimize(predicate) == always_true_p
