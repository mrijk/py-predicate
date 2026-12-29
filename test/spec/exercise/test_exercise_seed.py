import random
import re

import pytest

from predicate import ge_p, is_int_p
from predicate.spec.exercise import exercise
from predicate.spec.spec import SpecViolationError


def _identity(x: int, s: str) -> int:
    return x


async def _async_identity(x: int, s: str) -> int:
    return x


def _shared_type_var[T](x: T, y: list[T]) -> int:
    return 0


def _negative(x: int) -> int:
    return -1


_POSITIVE_RESULT = {"args": {"x": is_int_p}, "ret": ge_p(0)}


@pytest.mark.parametrize("f", [pytest.param(_identity, id="sync"), pytest.param(_async_identity, id="async")])
async def test_exercise_same_seed_gives_same_inputs(f, collect_all):
    first = await collect_all(exercise(f, n=10, seed=7))
    second = await collect_all(exercise(f, n=10, seed=7))

    assert first == second


async def test_exercise_different_seeds_give_different_inputs(collect_all):
    first = await collect_all(exercise(_identity, n=10, seed=1))
    second = await collect_all(exercise(_identity, n=10, seed=2))

    assert first != second


async def test_exercise_same_seed_gives_same_type_var_bindings(collect_all):
    first = await collect_all(exercise(_shared_type_var, n=10, seed=3))
    second = await collect_all(exercise(_shared_type_var, n=10, seed=3))

    assert repr(first) == repr(second)


def test_exercise_leaves_the_callers_random_state_alone():
    before = random.getstate()

    list(exercise(_identity, n=10, seed=1))

    assert random.getstate() == before


def test_exercise_violation_reports_the_given_seed():
    with pytest.raises(SpecViolationError, match=r"\(seed=42\)$"):
        list(exercise(_negative, _POSITIVE_RESULT, n=3, seed=42))


def test_exercise_violation_reports_the_chosen_seed_and_replays_with_it():
    with pytest.raises(SpecViolationError) as chosen:
        list(exercise(_negative, _POSITIVE_RESULT, n=3))
    seed = int(re.search(r"\(seed=(\d+)\)$", str(chosen.value)).group(1))

    with pytest.raises(SpecViolationError) as replayed:
        list(exercise(_negative, _POSITIVE_RESULT, n=3, seed=seed))

    assert str(replayed.value) == str(chosen.value)
