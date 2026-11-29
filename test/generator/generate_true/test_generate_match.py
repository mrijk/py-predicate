import pytest
from more_itertools import take

from generator.generate_true.helpers import assert_generated_true
from predicate import (
    always_false_p,
    exactly_n,
    generate_true,
    is_bool_p,
    is_float_p,
    is_int_p,
    is_str_p,
    match_p,
    optional,
    plus,
    repeat,
    star,
)


@pytest.mark.parametrize(
    "predicates",
    [
        (is_int_p,),
        (is_int_p, is_str_p),
        (exactly_n(3, is_int_p),),
        (exactly_n(3, is_int_p), is_bool_p, exactly_n(2, is_float_p), is_str_p),
        (repeat(3, 4, is_int_p), is_str_p),
        (star(is_int_p),),
        (star(is_int_p), is_str_p),
        (plus(is_int_p),),
        (plus(is_int_p), is_str_p),
        (optional(is_int_p),),
        (optional(is_int_p), is_str_p),
    ],
)
def test_generate_match(predicates):
    predicate = match_p(*predicates)

    assert_generated_true(predicate)


@pytest.mark.parametrize("full_match", [False, True])
def test_generate_match_empty_pattern(full_match):
    assert_generated_true(match_p(full_match=full_match))


@pytest.mark.parametrize("quantifier", [plus(always_false_p), repeat(2, 3, always_false_p)])
def test_generate_match_unsatisfiable_repeat(quantifier):
    # #454: a repeat needing a match can't be satisfied, so nothing may be generated
    assert take(3, generate_true(match_p(quantifier))) == []
