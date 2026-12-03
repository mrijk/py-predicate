import pytest

from generator.generate_false.helpers import assert_generated_false
from predicate import compile_predicate, ge_p, is_int_p, lt_p
from predicate.result import unwrap


@pytest.mark.parametrize("predicate", [ge_p(0), is_int_p, ge_p(0) & lt_p(10)])
def test_generate_compiled(predicate):
    assert_generated_false(unwrap(compile_predicate(predicate)))
