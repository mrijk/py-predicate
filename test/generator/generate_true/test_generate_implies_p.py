import pytest
from more_itertools import take

from generator.generate_true.helpers import assert_generated_true
from predicate import always_true_p, eq_p, ge_p, implies_p, is_int_p, is_str_p
from predicate.generator.helpers import random_predicates_like


@pytest.mark.parametrize("other", [ge_p(5), eq_p("a"), is_int_p, is_str_p, always_true_p, ge_p(0) & is_int_p], ids=repr)
def test_generate_implies_p(other):
    assert_generated_true(implies_p(other))


@pytest.mark.parametrize(
    "other, sample", [(ge_p(5), 1), (eq_p("a"), "a"), (is_str_p, "a"), (always_true_p, 1)], ids=repr
)
def test_random_predicates_like_applies_to_the_values_of_the_predicate(other, sample):
    values = take(20, random_predicates_like(other))

    assert values
    assert all(type(p(sample)) is bool for p in values)
