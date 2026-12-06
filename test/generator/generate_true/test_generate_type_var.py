from functools import reduce

import pytest

from generator.generate_true.helpers import assert_generated_true
from predicate import is_float_p, is_int_p, is_str_p
from predicate.type_var_predicate import ConstrainedTypeVarPredicate, FreeTypeVarPredicate


@pytest.mark.parametrize(
    "predicate",
    [
        FreeTypeVarPredicate(),
        ConstrainedTypeVarPredicate(is_int_p, is_str_p),
        reduce(ConstrainedTypeVarPredicate, [is_int_p, is_str_p, is_float_p]),
    ],
    ids=repr,
)
def test_generate_true_type_var(predicate):
    assert_generated_true(predicate)
