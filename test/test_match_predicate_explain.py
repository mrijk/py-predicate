import pytest

from predicate import (
    eq_p,
    explain,
    ge_p,
    is_int_p,
    is_str_p,
    optional,
    plus,
    repeat,
    star,
)
from predicate.match_predicate import match_p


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


def test_optional_explains_a_missing_item_for_what_follows():
    predicate = match_p(optional(is_int_p), is_str_p)

    assert explain(predicate, [])["reason"]["reason"] == "Iterable has no item left to match against is_str_p"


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


def test_match_explain_iterable_too_short():
    predicate = match_p(eq_p(1), eq_p(2))

    expected = {
        "reason": {"reason": "Iterable has no item left to match against eq_p(2)", "result": False},
        "result": False,
    }
    assert explain(predicate, [1]) == expected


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
