import pytest

from predicate import always_true_p, eq_p, explain, in_p, is_int_p, is_list_of_p
from predicate.accepts_predicate import accepts_p


@pytest.mark.parametrize(
    "predicate, accepted",
    [
        (eq_p(2), int),
        (eq_p("foo"), str),
        (eq_p(3.14), float),
        (eq_p(2) | eq_p(3), int),
        (eq_p(2) | eq_p("a"), int),
        (eq_p(2) | eq_p("a"), str),
        (eq_p(2) ^ eq_p("a"), int),
        (eq_p(2) ^ eq_p("a"), str),
        (in_p(5), int),
        (in_p(5), str),
        (always_true_p, int),
        (always_true_p, str),
    ],
)
def test_accepts(predicate, accepted):
    assert accepts_p(predicate=predicate)(accepted)


@pytest.mark.parametrize(
    "predicate, rejected",
    [
        (eq_p(2), bool),
        (eq_p(2), str),
        (eq_p("foo"), bool),
        (eq_p("foo"), int),
        (eq_p(3.14), str),
        (eq_p(3.14), int),
        (eq_p(3.14), bool),
        (eq_p(2) | eq_p(3), bool),
        (eq_p(2) | eq_p(3), str),
        (eq_p(2) | eq_p(3), float),
    ],
)
def test_rejects(predicate, rejected):
    assert not accepts_p(predicate=predicate)(rejected)


def test_accepts_explain():
    accepts = accepts_p(predicate=eq_p(2))

    assert explain(accepts, str) == {"reason": "eq_p(2) does not accept type str", "result": False}


def test_accepts_generic_alias_class_does_not_raise():
    assert not accepts_p(is_list_of_p(is_int_p))(int)


def test_accepts_explain_of_a_non_class():
    assert accepts_p(eq_p(2)).explain_failure(list[int]) == {"reason": "eq_p(2) does not accept type list"}
