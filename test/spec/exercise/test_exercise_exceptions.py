import pytest

from predicate import (
    is_float_p,
    is_int_p,
)
from predicate.spec.exercise import exercise
from predicate.spec.spec import Spec, SpecViolationError


def test_exercise_raises_spec_violation():
    from predicate import SpecViolationError

    def double(x):
        return x * 3

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_int_p, "fn": lambda x, ret: ret == x * 2}

    with pytest.raises(SpecViolationError, match="fn constraint failed"):
        list(exercise(double, spec=spec))


def test_exercise_raises_expected():
    def inverse(x):
        if x == 0:
            raise ZeroDivisionError
        return 1 / x

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_float_p, "raises": ZeroDivisionError}

    result = list(exercise(inverse, spec=spec, n=50))

    assert any(isinstance(r, ZeroDivisionError) for _, r in result)


def test_exercise_raises_unexpected():
    def fail(x):
        raise KeyError

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_int_p, "raises": ValueError}

    with pytest.raises(SpecViolationError, match="unexpected exception KeyError"):
        list(exercise(fail, spec=spec))


def test_exercise_raises_without_spec():
    def fail(x):
        raise KeyError

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_int_p}

    with pytest.raises(KeyError):
        list(exercise(fail, spec=spec))
