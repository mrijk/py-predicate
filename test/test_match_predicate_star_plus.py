import pytest

from predicate import (
    explain,
    is_int_p,
    is_str_p,
    plus,
    star,
)
from predicate.match_predicate import match_p


@pytest.mark.parametrize("make", [list, iter])
def test_star_of_nothing(make):
    # an empty iterator is truthy, so it must not be mistaken for a non-empty input
    assert match_p(star(is_int_p))(make([]))
    assert match_p(star(is_int_p))(make([1, 2]))


def test_star_of_a_long_iterable():
    # beyond the recursion limit: star must not recurse once per item
    assert match_p(star(is_int_p))(list(range(5000)))
    assert match_p(star(is_int_p), is_str_p)([*range(5000), "a"])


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
