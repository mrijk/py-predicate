from predicate import (
    always_false_p,
    always_true_p,
    eq_p,
    in_p,
    is_none_p,
    is_not_none_p,
    ne_p,
    not_in_p,
)
from predicate.optimizer.predicate_optimizer import can_optimize, optimize
from predicate.set_predicates import is_real_subset_p, is_real_superset_p, is_subset_p, is_superset_p
from predicate.standard_predicates import (
    is_int_p,
    is_str_p,
)


def test_optimize_none_and_not_none():
    # None & ~None => False
    predicate = is_none_p & is_not_none_p

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_false_p


def test_optimize_not_none_and_none():
    # None & ~None => False
    predicate = is_not_none_p & is_none_p

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_false_p


def test_optimize_in_and_in():
    p1 = in_p([2, 3])
    p2 = in_p([2, 3, 4])

    predicate = p1 & p2

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == in_p({2, 3})


def test_optimize_in_and_in_single():
    p1 = in_p([2, 3])
    p2 = in_p([3, 4])

    predicate = p1 & p2

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == eq_p(3)


def test_optimize_in_and_in_empty():
    p1 = in_p([2, 3])
    p2 = in_p([4, 5])

    predicate = p1 & p2

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_false_p


def test_optimize_in_and_not_in():
    p1 = in_p([2, 3, 4])
    p2 = not_in_p([3, 5])

    predicate = p1 & p2

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == in_p({2, 4})


def test_optimize_in_and_not_in_single():
    p1 = in_p({2, 3, 4})
    p2 = not_in_p({2, 3})

    predicate = p1 & p2

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == eq_p(4)


def test_optimize_in_and_not_in_empty():
    p1 = in_p({2, 3})
    p2 = not_in_p({2, 3, 4})

    predicate = p1 & p2

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_false_p


def test_optimize_not_in_and_not_in():
    p = not_in_p({2, 3, 4})
    q = not_in_p({3, 5})

    predicate = p & q

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == not_in_p({2, 3, 4, 5})


def test_optimize_not_in_and_not_in_single():
    p1 = not_in_p({2})
    p2 = not_in_p({2})

    predicate = p1 & p2

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == ne_p(2)


def test_optimize_not_in_and_not_in_empty():
    p = not_in_p({})
    q = not_in_p({})

    predicate = p & q

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_true_p


def test_optimize_in_and_eq():
    p = in_p({2, 3, 4})
    q = eq_p(2)

    predicate = p & q

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == q


def test_optimize_is_instance_different():
    predicate = is_int_p & is_str_p

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_false_p


def test_optimize_is_subset():
    p = is_subset_p({1, 2, 3})
    q = is_real_subset_p({1, 2, 3})

    predicate = p & q

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == q


def test_optimize_is_superset():
    p = is_superset_p({1, 2, 3})
    q = is_real_superset_p({1, 2, 3})

    predicate = p & q

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == q


def test_optimize_is_subset_subset():
    p = is_subset_p({1, 2, 3})
    q = is_subset_p({2, 3, 4})

    predicate = p & q

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == is_subset_p({2, 3})


def test_optimize_is_subset_subset_empty():
    p = is_subset_p({1, 2, 3})
    q = is_subset_p({4, 5, 6})

    predicate = p & q

    assert can_optimize(predicate)

    optimized = optimize(predicate)

    assert optimized == always_false_p
