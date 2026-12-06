import pytest

from generator.generate_false.helpers import assert_generated_false
from predicate import always_true_p, eq_p, ge_p, implies_p, is_int_p, is_str_p


@pytest.mark.parametrize("other", [ge_p(5), eq_p("a"), is_int_p, is_str_p, always_true_p, ge_p(0) & is_int_p], ids=repr)
def test_generate_implies_p(other):
    assert_generated_false(implies_p(other))
