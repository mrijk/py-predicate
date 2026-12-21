import pytest

from predicate import always_false_p, always_true_p, can_optimize, eq_p, in_p, ne_p, not_in_p, optimize


def test_optimize_in_p_empty():
    in_empty = in_p({})

    assert can_optimize(in_empty)

    optimized = optimize(in_empty)

    assert optimized == always_false_p


def test_optimize_in_p_single():
    in_1 = in_p({1})

    assert can_optimize(in_1)

    optimized = optimize(in_1)

    assert optimized == eq_p(1)


def test_optimize_not_in_p_empty():
    not_in_empty = not_in_p({})

    assert can_optimize(not_in_empty)

    optimized = optimize(not_in_empty)

    assert optimized == always_true_p


def test_optimize_in_p_multiple():
    in_multiple = in_p({1, 2})

    assert not can_optimize(in_multiple)


def test_optimize_not_in_p_single():
    not_in_empty = not_in_p({1})

    assert can_optimize(not_in_empty)

    optimized = optimize(not_in_empty)

    assert optimized == ne_p(1)


def test_optimize_not_in_p_multiple():
    not_in_multiple = not_in_p({1, 2})

    assert not can_optimize(not_in_multiple)


@pytest.mark.parametrize("values", [[], (), {}, set(), range(0)])
def test_optimize_membership_empty_collections(values):
    assert optimize(in_p(values)) == always_false_p
    assert optimize(not_in_p(values)) == always_true_p


@pytest.mark.parametrize("values", [[1], (1,), {1}, {1: "a"}, range(1, 2), frozenset({1})])
def test_optimize_membership_single_member_collections(values):
    member = next(iter(values))

    assert optimize(in_p(values)) == eq_p(member)
    assert optimize(not_in_p(values)) == ne_p(member)


@pytest.mark.parametrize("values", ["", "a", "ab", b"", b"a", bytearray(b"a")])
def test_optimize_membership_str_and_bytes_are_left_alone(values):
    # x in "ab" is a substring test: it is true for "ab" and "" as well
    assert not can_optimize(in_p(values))
    assert not can_optimize(not_in_p(values))


@pytest.mark.parametrize("values, value", [("", ""), ("a", ""), ("ab", "ab"), ("ab", ""), (b"", b""), (b"a", b"")])
def test_optimize_membership_str_and_bytes_keep_their_meaning(values, value):
    assert optimize(in_p(values))(value) == in_p(values)(value)
    assert optimize(not_in_p(values))(value) == not_in_p(values)(value)


@pytest.mark.parametrize("value", ["ab", "", "a", "b"])
@pytest.mark.parametrize(
    "predicate",
    [in_p("ab") & eq_p("ab"), in_p("ab") & eq_p(""), not_in_p("ab") | ne_p("ab")],
)
def test_optimize_combined_with_string_membership_keeps_its_meaning(predicate, value):
    assert optimize(predicate)(value) == predicate(value)
