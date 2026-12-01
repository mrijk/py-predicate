import math

import pytest
from more_itertools import take

from generator.generate_false.helpers import assert_generated_false
from predicate import generate_false, is_close_p


@pytest.mark.parametrize(
    "predicate",
    [
        is_close_p(1.0),
        is_close_p(0.0, abs_tol=0.5),
        is_close_p(5.0, rel_tol=1.0),
        is_close_p(0.0, rel_tol=3.0),  # every finite float is close to 0
        is_close_p(0.0, abs_tol=1000.0),  # every sampled float is within the tolerance
    ],
)
def test_generate_false_is_close(predicate):
    assert_generated_false(predicate)


@pytest.mark.parametrize("predicate", [is_close_p(0.0, rel_tol=3.0), is_close_p(0.0, abs_tol=1000.0)])
def test_generate_false_is_close_with_wide_tolerance_ends_with_nan(predicate):
    # No sampled float fails, so it must give up after nan instead of searching forever
    values = list(generate_false(predicate))

    assert len(values) == 1
    assert math.isnan(values[0])


def test_generate_false_is_close_gives_floats_when_some_fail():
    values = take(20, generate_false(is_close_p(1.0)))

    assert len(values) == 20
    assert not any(is_close_p(1.0)(value) for value in values)
