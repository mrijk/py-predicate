from datetime import datetime
from uuid import UUID

import pytest
from more_itertools import take

from predicate import (
    all_p,
    ge_le_p,
    has_length_p,
    is_bool_p,
    is_complex_p,
    is_datetime_p,
    is_even_p,
    is_float_p,
    is_int_p,
    is_odd_p,
    is_str_p,
    is_uuid_p,
)
from predicate.generator.helpers import (
    generate_even_numbers,
    generate_odd_numbers,
    random_bools,
    random_bytes,
    random_complex_numbers,
    random_datetimes,
    random_floats,
    random_ints,
    random_strings,
    random_strings_greater,
    random_strings_lower,
)
from predicate.generator.random_stdlib import random_uuids, random_uuids_between


def test_random_bools():
    bools = take(10, random_bools())

    all_bool = all_p(is_bool_p)

    assert bools[0] is False
    assert bools[1] is True
    assert all_bool(bools)


def test_random_complex_numbers():
    complex_numbers = take(10, random_complex_numbers())

    all_complex = all_p(is_complex_p)

    assert all_complex(complex_numbers)


def test_random_datetimes():
    datetimes = take(10, random_datetimes())

    all_datetime = all_p(is_datetime_p)

    assert all_datetime(datetimes)


def test_random_datetimes_with_limits():
    lower = datetime(year=2025, month=1, day=1)
    upper = datetime(year=2026, month=12, day=31)

    datetimes = take(10, random_datetimes(lower=lower, upper=upper))

    all_datetime = all_p(is_datetime_p)

    assert all_datetime(datetimes)


def test_random_strings():
    strings = take(10, random_strings())

    all_str = all_p(is_str_p)

    assert all_str(strings)


def test_random_strings_with_limits():
    strings = take(10, random_strings(length_p=ge_le_p(1, 3)))

    all_str = all_p(is_str_p & has_length_p(length_p=ge_le_p(lower=1, upper=3)))

    assert all_str(strings)


def test_random_floats():
    floats = take(10, random_floats())

    all_float = all_p(is_float_p)

    assert all_float(floats)


def test_random_floats_with_limits():
    floats = take(10, random_floats(lower=-1.0, upper=1.0))

    all_float = all_p(is_float_p & ge_le_p(lower=-1.0, upper=1.0))

    assert all_float(floats)


def test_random_ints():
    ints = take(10, random_ints())

    all_int = all_p(is_int_p)

    assert all_int(ints)


def test_random_ints_with_limits():
    ints = take(10, random_ints(lower=10, upper=13))

    all_int = all_p(is_int_p & ge_le_p(lower=10, upper=13))

    assert all_int(ints)


def test_random_uuids():
    uuids = take(10, random_uuids())

    all_uuid = all_p(is_uuid_p)

    assert all_uuid(uuids)


def test_even_numbers():
    even_numbers = take(10, generate_even_numbers())

    all_even = all_p(is_even_p)

    assert all_even(even_numbers)


def test_odd_numbers():
    odd_numbers = take(10, generate_odd_numbers())

    all_odd = all_p(is_odd_p)

    assert all_odd(odd_numbers)


def test_random_uuids_between():
    lower, upper = UUID(int=100), UUID(int=200)

    values = take(50, random_uuids_between(lower.int, upper.int))

    assert values
    assert all(lower <= uuid <= upper for uuid in values)


@pytest.mark.parametrize(("lower", "upper"), [(5, 4), (-1, -1), (2**128, 2**128)])
def test_random_uuids_between_empty_range(lower, upper):
    assert list(random_uuids_between(lower, upper)) == []


@pytest.mark.parametrize("v", ["", "0", "abc", "Zz", "zzzzzzzzzz", "zzzzzzzzzzzz"])
def test_random_strings_greater(v):
    values = take(100, random_strings_greater(v))

    assert len(values) == 100
    assert all(value > v for value in values)


@pytest.mark.parametrize("v", ["0", "a", "abc", "Zz", "zzzzzzzzzz"])
def test_random_strings_lower(v):
    values = take(100, random_strings_lower(v))

    assert len(values) == 100
    assert all(value < v for value in values)


def test_random_strings_lower_empty():
    assert list(random_strings_lower("")) == []


def test_random_strings_and_bytes_with_empty_length_range():
    assert take(5, random_strings(length_p=ge_le_p(8, 7))) == []
    assert take(5, random_bytes(length_p=ge_le_p(1, 0))) == []
