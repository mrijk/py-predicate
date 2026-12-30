import pytest
from more_itertools import take

from generator.generate_false.helpers import assert_generated_false
from predicate import always_true_p, eq_p, ge_p, implies_p, is_int_p, is_str_p
from predicate.generator.generate_false import generate_false


@pytest.mark.parametrize("other", [ge_p(5), eq_p("a"), is_int_p, is_str_p, ge_p(0) & is_int_p], ids=repr)
def test_generate_implies_p(other):
    assert_generated_false(implies_p(other))


def test_generate_implies_always_true_p_has_no_false_value():
    # every predicate implies always_true_p
    assert not take(5, generate_false(implies_p(always_true_p)))
