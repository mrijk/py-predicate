import pytest

from predicate.spec.instrument import instrument
from predicate.spec.spec import SpecViolationError


@pytest.mark.parametrize(
    "raises, error",
    [
        (ValueError, ValueError("bad input")),
        ((ValueError, KeyError), KeyError("bad input")),
    ],
)
def test_instrument_raises_expected_exception_propagates(raises, error):
    @instrument({"args": {}, "raises": raises})
    def f(x: int) -> int:
        raise error

    with pytest.raises(type(error), match="bad input"):
        f(1)


@pytest.mark.parametrize(
    "raises, message",
    [
        (ValueError, "Unexpected exception TypeError for function f. Expected: ValueError"),
        ((ValueError, KeyError), "Unexpected exception TypeError for function f. Expected: ValueError, KeyError"),
    ],
)
def test_instrument_raises_unexpected_exception_is_a_spec_violation(raises, message):
    @instrument({"args": {}, "raises": raises})
    def f(x: int) -> int:
        raise TypeError("wrong type")

    with pytest.raises(SpecViolationError, match=message):
        f(1)


def test_instrument_raises_no_spec_propagates():
    @instrument
    def f(x: int) -> int:
        raise RuntimeError("oops")

    with pytest.raises(RuntimeError, match="oops"):
        f(1)


def test_instrument_raises_returns_value_when_nothing_raised():
    @instrument({"args": {}, "raises": ValueError})
    def f(x: int) -> int:
        return x * 2

    assert f(3) == 6


def test_instrument_raises_rejects_invalid_return_when_nothing_raised():
    @instrument({"args": {}, "raises": ValueError})
    def f(x: int) -> int:
        return "oops"  # type: ignore[return-value]

    with pytest.raises(SpecViolationError, match="Return predicate for function f failed"):
        f(1)
