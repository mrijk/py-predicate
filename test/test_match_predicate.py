import pytest

from predicate import (
    all_p,
    any_p,
    count_p,
    eq_p,
    exactly_n,
    explain,
    ge_p,
    has_length_p,
    is_float_p,
    is_int_p,
    is_str_p,
    le_p,
    lt_p,
    ne_p,
    optional,
    plus,
    recur_p,
    repeat,
    star,
)
from predicate.match_predicate import match_p
from predicate.star_predicate import wildcard


def test_match_p_default_full_match():
    predicate = match_p(is_int_p)
    assert not predicate.full_match


def test_match_first():
    predicate = match_p(is_int_p)

    assert predicate([1, "foo", "bar"])

    assert not predicate(["foo", "bar"])
    expected = {"reason": {"reason": "foo is not an instance of type int", "result": False}, "result": False}
    assert explain(predicate, ["foo", "bar"]) == expected

    assert repr(predicate) == "match_p(is_int_p)"


def test_match_first_two():
    predicate = match_p(eq_p(42), is_str_p)

    assert predicate([42, "foo", "bar"])

    assert not predicate([1, "foo", "bar"])

    assert not predicate([42, 1, "bar"])
    expected = {"reason": {"reason": "1 is not an instance of type str", "result": False}, "result": False}
    assert explain(predicate, [42, 1, "bar"]) == expected

    assert repr(predicate) == "match_p(eq_p(42), is_str_p)"


def test_match_with_recur_predicate():
    increasing = recur_p(predicate_n=ge_p)
    decreasing = recur_p(predicate_n=le_p)

    predicate = match_p(increasing, decreasing, full_match=True)

    assert predicate([1, 2, 3, 2, 1])
    assert not predicate([3, 2, 1, 2, 3])


def test_match_with_all_predicate():
    all_int = all_p(is_int_p)

    predicate = match_p(all_int, full_match=True)

    assert predicate([1, 2, 3, 2, 1])
    assert not predicate([1, 2, "foo"])


def test_match_with_any_predicate():
    any_int = any_p(is_int_p)

    predicate = match_p(any_int, full_match=True)

    assert predicate(["foo", "bar", 3, "foobar"])
    assert not predicate(["foo", "bar", 3.14, "foobar"])


@pytest.mark.skip("TODO: a match_p can contain one or more other match_p's")
def test_match_with_match_predicate():
    all_int = all_p(is_int_p)
    all_int_match = match_p(all_int)

    predicate = match_p(all_int_match, full_match=True)

    assert predicate([1, 2, 3, 2, 1])


@pytest.mark.skip("TODO")
def test_match_with_count_predicate():
    ge_1_eq_1 = count_p(predicate=ge_p(1), length_p=eq_p(1))

    predicate = match_p(ge_1_eq_1, full_match=True)

    assert predicate([1])


def test_match_with_has_length_predicate():
    has_length_3 = has_length_p(length_p=eq_p(3))

    predicate = match_p(has_length_3, full_match=True)

    assert predicate([1, 2, 3])
    assert not predicate([])
    assert not predicate([1, 2, 3, 4])


def test_match_first_n():
    three_ints = exactly_n(3, is_int_p)
    predicate = match_p(three_ints)

    assert predicate([1, 2, 3, "foo"])

    assert not predicate([1, "foo"])
    expected = {"reason": {"reason": "foo is not an instance of type int", "result": False}, "result": False}
    assert explain(predicate, [1, "foo"]) == expected

    assert not predicate([1, 2, "foo"])


def test_match_first_n_followed_by_m():
    three_ints = exactly_n(3, is_int_p)
    two_strings = exactly_n(2, is_str_p)
    predicate = match_p(three_ints, two_strings)

    assert predicate([1, 2, 3, "foo", "bar"])

    assert not predicate([1, "foo"])
    assert not predicate([1, 2, 3, "foo"])

    expected = {"reason": {"reason": "Not enough items in iterable, expected 2", "result": False}, "result": False}
    assert explain(predicate, [1, 2, 3, "foo"]) == expected


def test_match_optional():
    maybe_int = optional(is_int_p)
    predicate = match_p(maybe_int, is_str_p)

    assert predicate(["foo"])
    assert predicate([1, "foo"])

    assert not predicate([1, 2])

    expected = {"reason": {"reason": "2 is not an instance of type str", "result": False}, "result": False}
    assert explain(predicate, [1, 2]) == expected


def test_match_exactly_and_optional():
    maybe_int = optional(is_int_p)
    three_ints = exactly_n(3, is_int_p)

    predicate = match_p(maybe_int, three_ints, maybe_int)

    assert predicate([1, 2, 3])


def test_match_repeat():
    one_to_three = repeat(1, 3, is_int_p)

    predicate = match_p(one_to_three)

    assert predicate([1])
    assert predicate([1, 2])
    assert predicate([1, 2, 3])

    assert not predicate([])

    expected = {
        "reason": {"reason": "Expected between 1 and 3 matches of predicate `is_int_p`, found 0", "result": False},
        "result": False,
    }
    assert explain(predicate, []) == expected

    assert repr(predicate) == "match_p(repeat(1, 3, is_int_p))"


@pytest.mark.parametrize(
    "predicate, items, expected",
    [
        (match_p(repeat(1, 3, is_int_p)), ["a"], "Expected between 1 and 3 matches of predicate `is_int_p`, found 0"),
        (
            match_p(repeat(2, 3, is_int_p)),
            [1, "a"],
            "Expected between 2 and 3 matches of predicate `is_int_p`, found 1",
        ),
        (match_p(repeat(2, 3, is_int_p)), [1], "Expected between 2 and 3 matches of predicate `is_int_p`, found 1"),
        # enough repetitions: the failure is in what follows, explained for the most repetitions (2 here)
        (match_p(repeat(1, 2, is_int_p), is_str_p), [1, 2, 3], "3 is not an instance of type str"),
        (match_p(repeat(1, 2, is_int_p), is_str_p), [1, 2], "Iterable has no item left to match against is_str_p"),
    ],
)
def test_match_repeat_explains_how_many_matched(predicate, items, expected):
    assert not predicate(items)

    assert explain(predicate, items)["reason"]["reason"] == expected


@pytest.mark.parametrize("make", [list, tuple, iter])
def test_repeat_of_any_iterable(make):
    # every attempt reads all of the items, so an iterator must not be drained by the first one
    one_to_three = repeat(1, 3, is_int_p)

    assert one_to_three(make([1, 2]), predicates=[], full_match=True)
    assert not one_to_three(make([]), predicates=[], full_match=True)


@pytest.mark.parametrize("predicate", [exactly_n(2, is_int_p), repeat(1, 2, is_int_p)], ids=["exactly", "repeat"])
def test_full_match_needs_the_whole_iterable(predicate):
    assert match_p(predicate)([1, 2, 3])
    assert not match_p(predicate, full_match=True)([1, 2, 3])
    assert match_p(predicate, full_match=True)([1, 2])

    expected = "Iterable has more items than predicates to match"
    assert explain(match_p(predicate, full_match=True), [1, 2, 3])["reason"]["reason"] == expected


def two_items_then_fail():
    yield from (1, 2)
    raise AssertionError("read more items than needed")


@pytest.mark.parametrize("predicate", [exactly_n(2, is_int_p), repeat(1, 2, is_int_p)], ids=["exactly", "repeat"])
def test_only_the_needed_items_are_read_when_nothing_follows(predicate):
    # a partial match with nothing after it only looks at the first n items: the generator must not be asked for more
    assert match_p(predicate)(two_items_then_fail())


@pytest.mark.parametrize("predicate", [exactly_n(2, is_int_p), repeat(1, 2, is_int_p)], ids=["exactly", "repeat"])
@pytest.mark.parametrize("full_match", [False, True])
def test_iterator_with_predicates_after(predicate, full_match):
    # what follows reads the rest more than once, so the rest must not be a one-shot iterator
    assert match_p(predicate, is_str_p, full_match=full_match)(iter([1, 2, "a"]))
    assert not match_p(predicate, is_str_p, full_match=full_match)(iter([1, 2, 3]))


@pytest.mark.parametrize(
    "make, args",
    [(exactly_n, (-1, is_int_p)), (repeat, (-1, 2, is_int_p)), (repeat, (3, 1, is_int_p))],
    ids=["exactly negative", "repeat negative", "repeat m > n"],
)
def test_counts_that_cannot_match_are_rejected(make, args):
    with pytest.raises(ValueError, match="needs"):
        make(*args)


@pytest.mark.parametrize("make", [list, iter])
def test_star_of_nothing(make):
    # an empty iterator is truthy, so it must not be mistaken for a non-empty input
    assert match_p(star(is_int_p))(make([]))
    assert match_p(star(is_int_p))(make([1, 2]))


def test_star_of_a_long_iterable():
    # beyond the recursion limit: star must not recurse once per item
    assert match_p(star(is_int_p))(list(range(5000)))
    assert match_p(star(is_int_p), is_str_p)([*range(5000), "a"])


@pytest.mark.parametrize(
    "predicates, items, expected",
    [
        ((star(is_int_p), star(is_str_p)), [], True),
        ((star(is_int_p), optional(is_str_p)), [], True),
        ((plus(is_int_p), star(is_str_p)), [1], True),
        ((optional(is_int_p), star(is_str_p)), [], True),
        # an optional that matches nothing still has to leave an item for what follows
        ((optional(is_int_p), is_str_p), [], False),
        ((optional(is_int_p), is_str_p), ["a"], True),
        ((optional(is_int_p), is_str_p), [1, "a"], True),
        ((star(is_int_p), is_str_p), [], False),
    ],
)
def test_patterns_that_can_match_nothing(predicates, items, expected):
    assert match_p(*predicates)(items) == expected


def test_optional_explains_a_missing_item_for_what_follows():
    predicate = match_p(optional(is_int_p), is_str_p)

    assert explain(predicate, [])["reason"]["reason"] == "Iterable has no item left to match against is_str_p"


def test_match_repeat_and_exactly():
    one_to_three = repeat(1, 3, is_int_p)

    predicate = match_p(one_to_three, is_int_p)

    assert not predicate([])
    assert not predicate([1])
    assert predicate([1, 2])


def test_repeat_and_exactly_and_repeat():
    one_to_three_ints = repeat(1, 3, is_int_p)
    two_to_three_strings = repeat(2, 3, is_str_p)

    predicate = match_p(one_to_three_ints, is_float_p, two_to_three_strings)

    assert not predicate([1, 2, 3.0, "foo"])
    assert predicate([1, 2, 3.0, "foo", "bar"])

    assert repr(predicate) == "match_p(repeat(1, 3, is_int_p), is_float_p, repeat(2, 3, is_str_p))"


def test_match_star_full_match():
    # With full_match=True, star followed by is_str_p must consume the entire iterable.
    # [1, "foo", "bar"] should fail because "bar" is leftover after star+str match.
    predicate = match_p(star(is_int_p), is_str_p, full_match=True)

    assert predicate([1, "foo"])
    assert not predicate([1, "foo", "bar"])

    result = explain(predicate, [1, "foo", "bar"])
    assert result["result"] is False


def test_match_star():
    zero_or_more_ints = star(is_int_p)

    predicate = match_p(zero_or_more_ints)

    assert predicate([])
    assert predicate([1, 2])

    assert not predicate(["foo"])

    expected = {"reason": {"reason": "foo is not an instance of type int", "result": False}, "result": False}
    assert explain(predicate, ["foo"]) == expected

    assert repr(predicate) == "match_p(star(is_int_p))"


def test_match_star_and_str():
    zero_or_more_ints = star(is_int_p)

    predicate = match_p(zero_or_more_ints, is_str_p)

    assert predicate(["foo"])
    assert predicate([1, 2, "foo"])


def test_match_any_int():
    predicate = match_p(wildcard, is_int_p, wildcard)

    assert not predicate(["foo", "bar"])
    assert predicate(["foo", "bar", 1, "foo", "bar"])

    assert repr(predicate) == "match_p(star(always_true_p), is_int_p, star(always_true_p))"


def test_match_int_followed_by_str():
    predicate = match_p(wildcard, is_int_p, is_str_p, wildcard)

    assert not predicate(["foo", 1])
    assert predicate([3.14, 1, "foo", 3.14])

    assert repr(predicate) == "match_p(star(always_true_p), is_int_p, is_str_p, star(always_true_p))"


def test_match_exactly_with_not():
    two_strings = exactly_n(2, is_str_p)

    predicate = match_p(two_strings, optional(~is_str_p))

    assert not predicate(["foo", "bar", "foobar"])
    assert predicate(["foo", "bar"])

    assert repr(predicate) == "match_p(exactly(2, is_str_p), optional(~is_str_p))"


def test_match_plus():
    one_or_more_ints = plus(is_int_p)

    predicate = match_p(one_or_more_ints)

    assert predicate([1])
    assert predicate([1, 2])

    assert not predicate([])
    assert not predicate(["foo"])

    expected = {
        "reason": {"reason": "Iterable should have at least one element to match against is_int_p", "result": False},
        "result": False,
    }
    assert explain(predicate, []) == expected

    assert repr(predicate) == "match_p(plus(is_int_p))"


def test_match_plus_and_str():
    one_or_more_ints = plus(is_int_p)

    predicate = match_p(one_or_more_ints, is_str_p)

    assert predicate([1, "foo"])

    assert not predicate([])
    assert not predicate(["foo"])
    assert not predicate([1])

    assert repr(predicate) == "match_p(plus(is_int_p), is_str_p)"


def test_match_plus_explain_failing_first_item():
    predicate = match_p(plus(is_int_p))

    expected = {"reason": {"reason": "foo is not an instance of type int", "result": False}, "result": False}
    assert explain(predicate, ["foo"]) == expected


def test_match_optional_explain_item_not_matching():
    # item doesn't match optional's predicate and fallback also fails
    predicate = match_p(optional(is_int_p), is_str_p)

    assert not predicate([3.14, 5])
    result = explain(predicate, [3.14, 5])
    assert result["result"] is False


def test_match_optional_explain_no_following_predicates():
    # optional with no following predicates, item doesn't match
    predicate = match_p(optional(is_int_p))

    assert not predicate(["foo"])
    result = explain(predicate, ["foo"])
    assert result["result"] is False


def test_match_explain_optional_repetition_predicate():
    # explain() path through reason() with OptionalPredicate (lines 48-49 of match_predicate.py)
    predicate = match_p(optional(is_int_p), is_str_p)

    assert not predicate([1, 2, "foo"])
    result = explain(predicate, [1, 2, "foo"])
    assert result["result"] is False


def test_match_explain_plus_repetition_predicate():
    # explain() path through reason() with PlusPredicate (lines 48-49 of match_predicate.py)
    predicate = match_p(plus(is_int_p), is_str_p)

    assert not predicate([1, 2])
    result = explain(predicate, [1, 2])
    assert result["result"] is False


def test_match_no_predicates():
    assert match_p()([])
    assert match_p()([1, 2])


def test_match_no_predicates_full_match():
    predicate = match_p(full_match=True)

    assert predicate([])
    assert not predicate([1])

    expected = {
        "reason": {"reason": "Iterable has more items than predicates to match", "result": False},
        "result": False,
    }
    assert explain(predicate, [1]) == expected


def test_match_explain_iterable_too_short():
    predicate = match_p(eq_p(1), eq_p(2))

    expected = {
        "reason": {"reason": "Iterable has no item left to match against eq_p(2)", "result": False},
        "result": False,
    }
    assert explain(predicate, [1]) == expected


@pytest.mark.parametrize(
    "predicate, value, expected",
    [
        (ge_p(0), [0, 1], True),
        (ge_p(1), [0, 1], False),
        (ne_p(1), [0, 1], True),
        (lt_p(0), [0, 1], False),
        (eq_p(0) | ge_p(5), [0, 1], True),
        (eq_p(1) & ge_p(5), [1, 0], False),
        (~eq_p(0), [0, 1], False),
    ],
)
def test_match_single_item_predicates(predicate, value, expected):
    # Predicates without their own consumes match a single item; they used to raise NotImplementedError
    assert match_p(predicate)(value) is expected


def test_match_single_item_predicates_full_match():
    assert match_p(is_int_p, ge_p(1), full_match=True)([0, 1])
    assert not match_p(is_int_p, ge_p(5), full_match=True)([0, 1])
    assert not match_p(ge_p(0), full_match=True)([0, 1])


def test_match_single_item_predicate_explain():
    expected = {"result": False, "reason": {"result": False, "reason": "-1 is not greater or equal to 0"}}

    assert explain(match_p(ge_p(0)), [-1]) == expected


def test_match_star_explain_failing_item_after_leading_matches():
    predicate = match_p(star(is_int_p))

    expected = {"reason": {"reason": "foo is not an instance of type int", "result": False}, "result": False}
    assert explain(predicate, [1, 2, "foo", 3]) == expected


def test_match_star_explain_remaining_predicates_fail():
    predicate = match_p(star(is_int_p), is_str_p)

    expected = {
        "reason": {"reason": "Iterable has no item left to match against is_str_p", "result": False},
        "result": False,
    }
    assert explain(predicate, [1, 2, 3]) == expected
    assert explain(predicate, []) == expected


def test_match_plus_explain_remaining_predicates_fail():
    predicate = match_p(plus(is_int_p), is_str_p)

    expected = {
        "reason": {"reason": "Iterable has no item left to match against is_str_p", "result": False},
        "result": False,
    }
    assert explain(predicate, [1, 2]) == expected
