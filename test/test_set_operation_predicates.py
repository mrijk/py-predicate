import pytest
from generator.generate_false.helpers import assert_generated_false
from generator.generate_true.helpers import assert_generated_true

from predicate import (
    difference_p,
    eq_p,
    equals_set_p,
    explain,
    ge_p,
    generate_false,
    generate_true,
    has_length_p,
    intersection_p,
    is_empty_p,
    is_int_p,
    is_partition_of_p,
    is_set_like_p,
    multiset_subset_p,
    symmetric_difference_p,
    union_p,
)

SET_OPERATIONS = [intersection_p, union_p, difference_p, symmetric_difference_p]


@pytest.mark.parametrize(
    "predicate, value, expected",
    [
        (intersection_p({1, 2}, has_length_p(ge_p(1))), {2, 3}, True),
        (intersection_p({1, 2}, has_length_p(ge_p(1))), {3}, False),
        (intersection_p({1, 2}, has_length_p(ge_p(1))), [2, 3, 2], True),  # lists are converted
        (union_p({1, 2}, has_length_p(eq_p(3))), {3}, True),
        (union_p({1, 2}, has_length_p(eq_p(3))), {1}, False),
        (difference_p({1, 2}, is_empty_p), {1}, True),
        (difference_p({1, 2}, is_empty_p), {1, 3}, False),
        (symmetric_difference_p({1, 2}, is_empty_p), [2, 1], True),
        (symmetric_difference_p({1, 2}, is_empty_p), {1}, False),
        (intersection_p({1, 2}, is_empty_p), 5, False),  # not iterable
        (intersection_p({1, 2}, is_empty_p), [[1]], False),  # unhashable elements
        (intersection_p({1, 2}, is_empty_p), {3: "a"}, True),  # a dict is converted via its keys
    ],
)
def test_set_operation(predicate, value, expected):
    assert predicate(value) is expected


@pytest.mark.parametrize("operation", SET_OPERATIONS)
def test_set_operation_repr(operation):
    assert repr(operation({1}, eq_p({2}))) == f"{operation.__name__}({{1}}, eq_p({{2}}))"


@pytest.mark.parametrize("operation", SET_OPERATIONS)
def test_set_operation_children(operation):
    assert list(operation({1}, is_empty_p).children) == [is_empty_p]


def test_set_operation_equality():
    assert intersection_p({1}, is_empty_p) == intersection_p({1}, is_empty_p)
    assert intersection_p({1}, is_empty_p) != union_p({1}, is_empty_p)


def test_set_operation_composes():
    predicate = intersection_p({1, 2}, is_empty_p) | union_p({1, 2}, has_length_p(eq_p(4)))

    assert predicate({3})
    assert predicate({3, 4})
    assert not predicate({1, 3, 4, 5, 6})


def test_set_operation_explain():
    assert explain(intersection_p({1, 2}, is_empty_p), {1})["reason"]["reason"]
    assert "can't be converted" in explain(intersection_p({1, 2}, is_empty_p), 5)["reason"]


@pytest.mark.parametrize(
    "predicate",
    [
        intersection_p({1, 2}, has_length_p(ge_p(1))),
        union_p({1, 2}, has_length_p(ge_p(5))),
        difference_p({1, 2}, eq_p({100})),  # only reachable by inverting the operation
        symmetric_difference_p({1, 2}, is_empty_p),
        symmetric_difference_p({1, 2}, eq_p({7, 8})),
    ],
)
def test_generate_set_operation(predicate):
    assert_generated_true(predicate)
    assert_generated_false(predicate)


def test_generate_set_operation_always_true():
    predicate = intersection_p(set(), is_empty_p)

    assert_generated_true(predicate)
    assert list(generate_false(predicate)) == []


def test_is_set_like():
    assert is_set_like_p({1})
    assert is_set_like_p(frozenset({1}))
    assert is_set_like_p({1: 2}.keys())
    assert is_set_like_p({1: 2}.items())
    assert not is_set_like_p([1])
    assert not is_set_like_p({1: 2})


def test_generate_is_set_like():
    assert_generated_true(is_set_like_p)
    assert_generated_false(is_set_like_p)


@pytest.mark.parametrize(
    "value, expected",
    [
        ({1, 2, 3}, True),
        ([3, 1, 2, 2], True),
        ((1, 2, 3), True),
        ({1, 2}, False),
        ({1, 2, 3, 4}, False),
        (5, False),
        ([[1]], False),
    ],
)
def test_equals_set(value, expected):
    assert equals_set_p({1, 2, 3})(value) is expected


def test_equals_set_repr():
    assert repr(equals_set_p({1})) == "equals_set_p({1})"


@pytest.mark.parametrize("v", [{1, 2, 3}, set()])
def test_generate_equals_set(v):
    assert_generated_true(equals_set_p(v))
    assert_generated_false(equals_set_p(v))


@pytest.mark.parametrize(
    "value, expected",
    [
        ("ab", True),
        ("aab", True),
        ("aabb", False),  # b occurs too often
        ("abc", False),  # c does not occur
        ("", True),
        ([], True),
        (5, False),
    ],
)
def test_multiset_subset(value, expected):
    assert multiset_subset_p("aab")(value) is expected


def test_multiset_subset_accepts_mapping():
    assert multiset_subset_p({"a": 2})("aa")
    assert not multiset_subset_p({"a": 2})("aaa")


def test_multiset_subset_repr():
    assert repr(multiset_subset_p("a")) == "multiset_subset_p(Counter({'a': 1}))"


@pytest.mark.parametrize("v", ["aab", ""])
def test_generate_multiset_subset(v):
    assert_generated_true(multiset_subset_p(v))
    assert_generated_false(multiset_subset_p(v))


@pytest.mark.parametrize(
    "value, expected",
    [
        ([{1}, {2, 3}], True),
        ([{1, 2, 3}], True),
        ([frozenset({1}), frozenset({2}), frozenset({3})], True),
        ({frozenset({1}), frozenset({2, 3})}, True),
        ([{1}, {2}], False),  # 3 is missing
        ([{1, 2}, {2, 3}], False),  # not disjoint
        ([{1}, {1}, {2, 3}], False),  # repeated block
        ([{1}, {2, 3}, set()], False),  # empty block
        ([{1}, {2, 3}, {4}], False),  # 4 is extra
        ([[1], [2, 3]], False),  # blocks are no sets
        ([], False),
        (5, False),
    ],
)
def test_is_partition_of(value, expected):
    assert is_partition_of_p({1, 2, 3})(value) is expected


def test_is_partition_of_empty_set():
    assert is_partition_of_p(set())([])
    assert not is_partition_of_p(set())([set()])


@pytest.mark.parametrize(
    "value, reason",
    [
        (5, "not a collection"),
        ([[1]], "not a collection of sets"),
        ([{1}, {2, 3}, set()], "empty set"),
        ([{1, 2}, {2, 3}], "not disjoint"),
        ([{1}], "union"),
    ],
)
def test_is_partition_of_explain(value, reason):
    assert reason in explain(is_partition_of_p({1, 2, 3}), value)["reason"]


def test_is_partition_of_repr():
    assert repr(is_partition_of_p({1})) == "is_partition_of_p({1})"


@pytest.mark.parametrize("v", [{1, 2, 3}, {1}, set()])
def test_generate_is_partition_of(v):
    assert_generated_true(is_partition_of_p(v))
    assert_generated_false(is_partition_of_p(v))


def test_generate_set_operation_with_inner_generator():
    assert_generated_true(intersection_p({1, 2}, has_length_p(ge_p(1))) & ~is_int_p)


@pytest.mark.parametrize(
    "predicate",
    [
        intersection_p({1, 2}, is_int_p),  # the inner predicate only accepts ints, never a collection to seed with
        union_p({1}, eq_p(range(10**12))),  # a collection far too large to turn into a set
    ],
)
def test_generate_set_operation_with_unusable_seeds(predicate):
    # these used to hang: the seeds from the inner predicate never produced a candidate
    assert list(generate_true(predicate)) == []
