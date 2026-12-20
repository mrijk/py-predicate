import pytest

from predicate.spec.instrument import instrument
from predicate.spec.spec import Spec, SpecViolationError


def test_instrument_raises_expected_exception() -> None:
    spec: Spec = {"args": {}, "raises": ValueError}

    @instrument(spec)
    def f(x: int) -> int:
        raise ValueError("bad input")

    with pytest.raises(ValueError, match="bad input"):
        f(1)


def test_instrument_raises_unexpected_exception() -> None:
    spec: Spec = {"args": {}, "raises": ValueError}

    @instrument(spec)
    def f(x: int) -> int:
        raise TypeError("wrong type")

    with pytest.raises(SpecViolationError, match="Unexpected exception TypeError for function f. Expected: ValueError"):
        f(1)


def test_instrument_raises_no_spec_propagates() -> None:
    @instrument
    def f(x: int) -> int:
        raise RuntimeError("oops")

    with pytest.raises(RuntimeError, match="oops"):
        f(1)


def test_instrument_raises_not_raised_validates_return() -> None:
    spec: Spec = {"args": {}, "raises": ValueError}

    @instrument(spec)
    def f(x: int) -> int:
        return x * 2

    assert f(3) == 6


def test_instrument_raises_unexpected_includes_expected_type() -> None:
    spec: Spec = {"args": {}, "raises": ValueError}

    @instrument(spec)
    def f(x: int) -> int:
        raise TypeError("wrong")

    with pytest.raises(SpecViolationError, match="Expected: ValueError"):
        f(1)


def test_instrument_raises_unexpected_includes_multiple_expected_types() -> None:
    spec: Spec = {"args": {}, "raises": (ValueError, KeyError)}

    @instrument(spec)
    def f(x: int) -> int:
        raise TypeError("wrong")

    with pytest.raises(SpecViolationError, match="Expected: ValueError, KeyError"):
        f(1)
