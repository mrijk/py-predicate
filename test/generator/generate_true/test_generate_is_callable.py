import pytest

from generator.generate_true.helpers import assert_generated_true
from predicate import always_false_p, always_true_p, eq_p, in_p, is_int_p
from predicate.generator.generate_true import generate_true
from predicate.is_callable_predicate import IsCallablePredicate, is_callable_p


def test_generate_is_callable_no_params():
    predicate = is_callable_p([], bool)

    assert_generated_true(predicate)


def test_generate_is_callable_with_params():
    predicate = is_callable_p([int, str], bool)

    assert_generated_true(predicate)


def test_generate_is_callable_with_predicates():
    predicate = is_callable_p([in_p({int, str})], eq_p(bool))

    assert_generated_true(predicate)


@pytest.mark.parametrize(
    "predicate",
    [
        IsCallablePredicate((always_false_p,), always_true_p),
        IsCallablePredicate((is_int_p, always_false_p), always_true_p),
        IsCallablePredicate((is_int_p,), always_false_p),
    ],
    ids=["unsatisfiable param", "unsatisfiable second param", "unsatisfiable return"],
)
def test_generate_is_callable_unsatisfiable_generates_nothing(predicate):
    # no annotation satisfies the parameter or return predicate, so no callable can satisfy this one
    assert list(generate_true(predicate)) == []
