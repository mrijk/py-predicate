from predicate import (
    always_true_p,
    can_optimize,
    eq_p,
    in_p,
    ne_p,
    not_in_p,
    optimize,
)


def test_optimize_multiple_eq():
    # x == 2 or x == 3 => x in (2, 3)
    eq_2 = eq_p(2)
    eq_3 = eq_p(3)

    predicate = eq_2 | eq_3

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == in_p({2, 3})


def test_optimize_in_and_in():
    p = in_p({2, 3})
    q = in_p({4, 5})

    predicate = p | q

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == in_p({2, 3, 4, 5})


def test_optimize_in_and_not_in():
    p = in_p({2, 3})
    q = not_in_p({2, 3, 4, 5})

    predicate = p | q

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == not_in_p({4, 5})


def test_optimize_in_and_not_in_single():
    p = in_p([2])
    q = not_in_p({2, 3})

    predicate = p | q

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == ne_p(3)


def test_optimize_in_and_not_in_empty():
    p1 = in_p({3, 4, 5})
    p2 = not_in_p({4, 5})

    predicate = p1 | p2

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_true_p


def test_or_optimize_eq_or_in():
    p1 = eq_p(5)
    p2 = in_p({2, 3, 4})

    predicate = p1 | p2

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == in_p({2, 3, 4, 5})


def test_or_optimize_in_or_eq():
    p = in_p({2, 3, 4})
    q = eq_p(5)

    predicate = p | q

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == in_p({2, 3, 4, 5})


def test_optimize_not_in_or_not_in():
    # not_in({1, 2}) | not_in({2, 3}) = not_in({2})

    predicate = not_in_p({1, 2}) | not_in_p({2, 3})

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == ne_p(2)


def test_optimize_not_in_or_not_in_disjoint():
    # not_in({1, 2}) | not_in({3, 4}) = always_true  [disjoint sets → empty intersection]

    predicate = not_in_p({1, 2}) | not_in_p({3, 4})

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_true_p


def test_optimize_not_in_or_not_in_same():
    # not_in({1, 2}) | not_in({1, 2}) = not_in({1, 2})  [identical sets]

    predicate = not_in_p({1, 2}) | not_in_p({1, 2})

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == not_in_p({1, 2})


def test_optimize_in_or_eq_already_in():
    # in({1, 2, 3}) | eq(2): 2 is already covered by in, should not add duplicate

    predicate = in_p({1, 2, 3}) | eq_p(2)

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == in_p({1, 2, 3})


def test_optimize_eq_or_in_already_in():
    # eq(2) | in({1, 2, 3}): 2 is already covered by in, symmetric case

    predicate = eq_p(2) | in_p({1, 2, 3})

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == in_p({1, 2, 3})
