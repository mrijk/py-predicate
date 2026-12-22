from itertools import islice

import pytest

from predicate import (
    bit_length_p,
    eq_p,
    generate_false,
    generate_true,
    has_all_bits_p,
    has_bit_set_p,
    is_byte_p,
    is_int32_p,
    is_int64_p,
    is_uint8_p,
    le_p,
    popcount_p,
)


def test_is_byte_p():
    assert is_byte_p(0)
    assert is_byte_p(255)
    assert not is_byte_p(-1)
    assert not is_byte_p(256)
    assert is_uint8_p is is_byte_p


def test_is_int32_p():
    assert is_int32_p(-(2**31))
    assert is_int32_p(2**31 - 1)
    assert not is_int32_p(-(2**31) - 1)
    assert not is_int32_p(2**31)


def test_is_int64_p():
    assert is_int64_p(-(2**63))
    assert is_int64_p(2**63 - 1)
    assert not is_int64_p(2**63)
    assert not is_int64_p(-(2**63) - 1)


def test_has_bit_set_p():
    assert has_bit_set_p(0)(1)
    assert has_bit_set_p(2)(0b100)
    assert not has_bit_set_p(1)(0b100)
    assert has_bit_set_p(1)(-1)
    with pytest.raises(ValueError, match="i must not be negative"):
        has_bit_set_p(-1)


def test_has_all_bits_p():
    p = has_all_bits_p(0b101)
    assert p(0b111)
    assert not p(0b100)
    assert has_all_bits_p(0)(0)
    with pytest.raises(ValueError, match="mask must not be negative"):
        has_all_bits_p(-1)


@pytest.mark.parametrize("p", [has_bit_set_p(3), has_all_bits_p(0b1011)])
def test_generate(p):
    assert all(p(x) for x in islice(generate_true(p), 20))
    assert not any(p(x) for x in islice(generate_false(p), 20))


def test_generate_false_empty_mask():
    assert list(generate_false(has_all_bits_p(0))) == []


def test_popcount_p():
    p = popcount_p(eq_p(1))
    assert p(8)
    assert not p(7)
    assert not p(0)


def test_bit_length_p():
    p = bit_length_p(le_p(8))
    assert p(255)
    assert p(0)
    assert not p(256)


@pytest.mark.parametrize("p", [popcount_p(eq_p(1)), bit_length_p(le_p(8))])
def test_generate_comp(p):
    assert all(p(x) for x in islice(generate_true(p), 10))
    assert not any(p(x) for x in islice(generate_false(p), 10))
