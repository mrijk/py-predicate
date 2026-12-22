from itertools import islice

import pytest

from predicate import coprime_with_p, divisible_by_p, generate_false, generate_true, is_factor_of_p, multiple_of_p
from predicate.explain import explain


def test_divisible_by_p():
    p = divisible_by_p(3)
    assert p(9)
    assert p(0)
    assert p(-6)
    assert not p(4)
    assert repr(p) == "divisible_by_p(3)"
    assert multiple_of_p is divisible_by_p


def test_divisible_by_zero():
    with pytest.raises(ValueError, match="n must not be zero"):
        divisible_by_p(0)


def test_coprime_with_p():
    p = coprime_with_p(9)
    assert p(4)
    assert p(-2)
    assert not p(6)
    assert repr(p) == "coprime_with_p(9)"


def test_is_factor_of_p():
    p = is_factor_of_p(12)
    assert p(3)
    assert p(-4)
    assert p(12)
    assert not p(5)
    assert not p(0)
    assert repr(p) == "is_factor_of_p(12)"


@pytest.mark.parametrize("p", [divisible_by_p(3), coprime_with_p(9), is_factor_of_p(12), is_factor_of_p(0)])
@pytest.mark.parametrize("generate, expected", [(generate_true, True), (generate_false, False)])
def test_generate(p, generate, expected):
    values = list(islice(generate(p), 10))

    assert values
    assert all(p(value) is expected for value in values)  # invariant over generated samples


def test_explain():
    assert explain(divisible_by_p(3), 4) == {"result": False, "reason": "4 is not divisible by 3"}
