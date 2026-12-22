from predicate import (
    all_p,
    always_false_p,
    always_true_p,
    any_p,
    can_optimize,
    eq_p,
    ge_p,
    in_p,
    is_empty_p,
    le_p,
    optimize,
)


def test_or_optimize_true_left(p):
    # True | p == True
    predicate = always_true_p | p

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_true_p


def test_or_optimize_right_false(p):
    # p | False == p
    predicate = p | always_false_p

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == p


def test_or_optimize_left_false(p):
    # False | p == p
    predicate = always_false_p | p

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == p


def test_or_optimize_true_right(p):
    # p | True == True
    predicate = p | always_true_p

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_true_p


def test_or_optimize_eq(p):
    # p | p == p
    same = p | p

    assert can_optimize(same)

    optimized = optimize(same)

    assert optimized == p


def test_or_optimize_eq_not_same(p, q):
    not_same = p | q

    assert not can_optimize(not_same)

    not_optimized = optimize(not_same)

    assert not_optimized == not_same


def test_or_optimize_right_not_same(p):
    # p | ~p == True

    predicate = p | ~p

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_true_p


def test_or_optimize_right_not_same_after_optimization(p):
    # p | ~p == True

    q = all_p(p)
    r = any_p(~p)

    predicate = q | r

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_true_p


def test_or_optimize_negate(p):
    # p | ~p == True
    predicate = p | ~p

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_true_p


def test_or_optimize_left_not_same(p):
    # ~p | p == True
    predicate = ~p | p

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_true_p


def test_or_optimize_not_not_same(p, q):
    # p | ~q with p != q
    predicate = p | q

    assert not can_optimize(predicate)


def test_optimize_or_any():
    ge_2 = ge_p(2)
    ge_3 = ge_p(3)
    any_ge_2 = any_p(ge_2)
    any_ge_3 = any_p(ge_3)

    predicate = any_ge_2 | any_ge_3

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == any_p(ge_2)


def test_or_optimize_not_optimize(p, q, r, s):
    # (p & q) | (r & s)

    predicate = (p & q) | (r & s)

    assert not can_optimize(predicate)


def test_optimize_nested_or(p, q):
    predicate = p | q | ~p

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_true_p


def test_optimize_nested_or_1(p, q, r, s):
    predicate = p | q | r | s | ~q

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_true_p


def test_or_optimize_all_or_any(p):
    predicate = all_p(p) | any_p(p)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == is_empty_p | any_p(p)


def test_or_optimize_any_or_all(p):
    predicate = any_p(p) | all_p(p)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == is_empty_p | any_p(p)


def test_or_optimize_right_is_or():
    # p | (q | r): right is OrPredicate → triggers case _, OrPredicate() swap
    predicate = ge_p(2) | (ge_p(3) | le_p(1))

    result = optimize(predicate)

    assert result is not None


def test_optimize_or_not_p_and_q(p, q):
    # p | (~p & q) == p | q
    predicate = p | (~p & q)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == p | q


def test_optimize_or_right_is_or_with_eq(p):
    # eq(1) | (eq(2) | p): right is OrPredicate, swap triggers, then eq(1)|eq(2) -> in({1,2})

    predicate = eq_p(1) | (eq_p(2) | p)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == in_p({1, 2}) | p


def test_optimize_and_or_and_inner_change(p, q, r, s):
    # (p & (q | q)) | (r & s): inner q|q simplifies to q, changing left child
    # falls into AndPredicate, AndPredicate case _ fallback

    predicate = (p & (q | q)) | (r & s)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == (p & q) | (r & s)


def test_optimize_or_implies_left():
    # ge(5) | ge(3): ge(5) implies ge(3), so result is ge(3)

    predicate = ge_p(5) | ge_p(3)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == ge_p(3)


def test_optimize_or_final_return(p, q):
    # (always_false | p) | q: left changes after optimization, no specific pattern matches
    # falls to final return which should give p | q

    predicate = (always_false_p | p) | q

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == p | q
