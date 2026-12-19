import pytest

from predicate import is_float_p, is_int_p
from predicate.spec.exercise import exercise
from predicate.spec.spec import Spec, SpecViolationError


async def test_exercise_raises_expected(collect_all):
    def inverse(x):
        if x == 0:
            raise ZeroDivisionError
        return 1 / x

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_float_p, "raises": ZeroDivisionError}

    result = await collect_all(exercise(inverse, spec=spec, n=50))

    assert any(isinstance(r, ZeroDivisionError) for _, r in result)


async def test_exercise_raises_unexpected(collect_all):
    def fail(x):
        raise KeyError

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_int_p, "raises": ValueError}

    with pytest.raises(SpecViolationError, match="unexpected exception KeyError"):
        await collect_all(exercise(fail, spec=spec))


async def test_exercise_raises_without_spec(collect_all):
    def fail(x):
        raise KeyError

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_int_p}

    with pytest.raises(KeyError):
        await collect_all(exercise(fail, spec=spec))
