from collections.abc import Iterator
from functools import partial
from typing import Annotated

from predicate.comp_predicate import CompPredicate, comp_p
from predicate.function_predicate import fn_p
from predicate.ge_predicate import ge_p
from predicate.generator.helpers import random_ints
from predicate.predicate import Predicate
from predicate.range_predicate import ge_le_p

is_byte_p = ge_le_p(0, 255)
"""Return True for an integer in 0..255."""

is_uint8_p = is_byte_p
"""Alias of is_byte_p."""

is_int32_p = ge_le_p(-(2**31), 2**31 - 1)
"""Return True for an integer that fits a signed 32-bit integer."""

is_int64_p = ge_le_p(-(2**63), 2**63 - 1)
"""Return True for an integer that fits a signed 64-bit integer."""


def _generate_all_bits(mask: int) -> Iterator[int]:
    yield from (x | mask for x in random_ints())


def _generate_missing_bit(mask: int) -> Iterator[int]:
    # clear the lowest bit of the mask; an empty mask is always satisfied, so nothing to generate
    yield from (x & ~(mask & -mask) for x in random_ints()) if mask else iter(())


def has_all_bits_p(mask: Annotated[int, ge_p(0)]) -> Predicate[int]:
    """Return True if all bits of the mask are set in the value (x & mask == mask), otherwise False."""
    if mask < 0:
        raise ValueError("has_all_bits_p: mask must not be negative")
    return fn_p(
        lambda x: x & mask == mask,
        generate_true_fn=partial(_generate_all_bits, mask),
        generate_false_fn=partial(_generate_missing_bit, mask),
    )


def has_bit_set_p(i: Annotated[int, ge_p(0)]) -> Predicate[int]:
    """Return True if bit i is set in the value, where bit 0 is the least significant, otherwise False."""
    if i < 0:
        raise ValueError("has_bit_set_p: i must not be negative")
    return has_all_bits_p(1 << i)


def popcount_p(predicate: Predicate[int]) -> CompPredicate[int, int]:
    """Return True if the number of set bits of the value (int.bit_count) satisfies the predicate."""
    return comp_p(int.bit_count, predicate)


def bit_length_p(predicate: Predicate[int]) -> CompPredicate[int, int]:
    """Return True if the bit length of the value (int.bit_length) satisfies the predicate."""
    return comp_p(int.bit_length, predicate)
