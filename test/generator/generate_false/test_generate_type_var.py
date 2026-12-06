from functools import reduce

import pytest
from more_itertools import take

from generator.generate_false.helpers import assert_generated_false
from predicate import generate_false, is_float_p, is_int_p, is_str_p
from predicate.type_var_predicate import ConstrainedTypeVarPredicate, FreeTypeVarPredicate


@pytest.mark.parametrize(
    "predicate",
    [
        ConstrainedTypeVarPredicate(is_int_p, is_str_p),
        reduce(ConstrainedTypeVarPredicate, [is_int_p, is_str_p, is_float_p]),
    ],
    ids=repr,
)
def test_generate_false_constrained_type_var(predicate):
    assert_generated_false(predicate)


def test_generate_false_free_type_var_accepts_everything():
    assert not take(5, generate_false(FreeTypeVarPredicate()))
