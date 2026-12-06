import pytest

from predicate import always_true_p, eq_p, explain, in_p, is_int_p, is_list_of_p
from predicate.accepts_predicate import accepts_p


@pytest.mark.parametrize(
    "predicate, accepted_types, rejected_types",
    [
        (eq_p(2), (int,), (bool, str)),
        (eq_p("foo"), (str,), (bool, int)),
        (eq_p(3.14), (float,), (str, int, bool)),
        (
            eq_p(2) | eq_p(3),
            (int,),
            (bool, str, float),
        ),
        (eq_p(2) | eq_p("a"), (int, str), ()),
        (eq_p(2) ^ eq_p("a"), (int, str), ()),
        (in_p(5), (int, str), ()),
        (always_true_p, (int, str), ()),
    ],
)
def test_accepts(predicate, accepted_types, rejected_types):
    accepts = accepts_p(predicate=predicate)

    for accepted in accepted_types:
        assert accepts(accepted)

    for rejected in rejected_types:
        assert not accepts(rejected)


def test_accepts_explain():
    accepts = accepts_p(predicate=eq_p(2))

    assert explain(accepts, str) == {"reason": "eq_p(2) does not accept type str", "result": False}


def test_accepts_generic_alias_class_does_not_raise():
    assert not accepts_p(is_list_of_p(is_int_p))(int)


def test_accepts_explain_of_a_non_class():
    assert accepts_p(eq_p(2)).explain_failure(list[int]) == {"reason": "eq_p(2) does not accept type list"}
