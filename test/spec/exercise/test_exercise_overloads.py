import re
from typing import overload

import pytest

from predicate import is_int_p
from predicate.spec.exercise import exercise
from predicate.spec.spec import InvalidSpecError, SpecViolationError, UnresolvedAnnotationWarning


@overload
def double(x: int) -> int: ...
@overload
def double(x: str) -> str: ...
def double(x):
    return x * 2


@overload
def wrong(x: int) -> int: ...
@overload
def wrong(x: str) -> str: ...
def wrong(x):
    return 1


@overload
def only_ints(x: int) -> int: ...
@overload
def only_ints(x: str) -> str: ...
def only_ints(x: int) -> int:
    return x


@overload
def partly(x: int) -> int: ...
@overload
def partly(x) -> str: ...
def partly(x):
    return x


@overload
def nothing(x) -> int: ...
@overload
def nothing(y) -> str: ...
def nothing(x):
    return x


@overload
async def double_async(x: int) -> int: ...
@overload
async def double_async(x: str) -> str: ...
async def double_async(x):
    return x * 2


class _Doubler:
    @overload
    def twice(self, x: int) -> int: ...
    @overload
    def twice(self, x: str) -> str: ...
    def twice(self, x):
        return x * 2

    @classmethod
    @overload
    def make(cls, x: int) -> int: ...
    @classmethod
    @overload
    def make(cls, x: str) -> str: ...
    @classmethod
    def make(cls, x):
        return x * 2

    @staticmethod
    @overload
    def shout(x: int) -> int: ...
    @staticmethod
    @overload
    def shout(x: str) -> str: ...
    @staticmethod
    def shout(x):
        return x * 2


async def test_exercise_overloads_keep_the_input_and_return_types_together(collect_all):
    calls = await collect_all(exercise(double, n=10))

    assert {type(x) for (x,), _ in calls} == {int, str}
    assert all(result == x * 2 and type(result) is type(x) for (x,), result in calls)


@pytest.mark.parametrize("n", [0, 1, 2, 5, 10])
async def test_exercise_overloads_make_n_calls(n, collect_all):
    calls = await collect_all(exercise(double, n=n))

    assert len(calls) == n


async def test_exercise_overloads_call_each_overload_when_n_allows(collect_all):
    calls = await collect_all(exercise(double, n=2))

    assert {type(x) for (x,), _ in calls} == {int, str}


async def test_exercise_overloads_replay_with_a_seed(collect_all):
    first = await collect_all(exercise(double, n=10, seed=7))
    second = await collect_all(exercise(double, n=10, seed=7))

    assert first == second


async def test_exercise_overloads_violation_names_the_overload_and_the_seed(collect_all):
    with pytest.raises(SpecViolationError, match=re.escape("(seed=3, overload wrong(x: str) -> str)")):
        await collect_all(exercise(wrong, n=4, seed=3))


async def test_exercise_overloads_are_not_used_when_the_implementation_is_annotated(collect_all):
    calls = await collect_all(exercise(only_ints, n=10))

    assert all(type(x) is int for (x,), _ in calls)


async def test_exercise_overloads_are_not_used_when_a_spec_is_given(collect_all):
    spec = {"args": {"x": is_int_p}, "ret": is_int_p}

    calls = await collect_all(exercise(double, spec=spec, n=10))

    assert all(type(x) is int for (x,), _ in calls)


async def test_exercise_overload_that_has_no_spec_is_skipped_with_a_warning(collect_all):
    with pytest.warns(UnresolvedAnnotationWarning, match=re.escape("Skipped overload partly(x) -> str")):
        calls = await collect_all(exercise(partly, n=6))

    assert len(calls) == 6
    assert all(type(x) is int for (x,), _ in calls)


async def test_exercise_overloads_without_any_spec_give_the_error_of_the_implementation(collect_all):
    with (
        pytest.warns(UnresolvedAnnotationWarning),
        pytest.raises(InvalidSpecError, match="Cannot derive spec for 'nothing'"),
    ):
        await collect_all(exercise(nothing, n=2))


@pytest.mark.parametrize(
    "method",
    [
        pytest.param(_Doubler().twice, id="bound_method"),
        pytest.param(_Doubler.make, id="classmethod"),
        pytest.param(_Doubler.shout, id="staticmethod"),
    ],
)
async def test_exercise_overloaded_methods(method, collect_all):
    calls = await collect_all(exercise(method, n=10))

    assert {type(x) for (x,), _ in calls} == {int, str}
    assert all(result == x * 2 for (x,), result in calls)


async def test_exercise_overloaded_async_function(collect_all):
    calls = await collect_all(exercise(double_async, n=10))

    assert {type(x) for (x,), _ in calls} == {int, str}
    assert all(result == x * 2 and type(result) is type(x) for (x,), result in calls)


async def test_exercise_overloaded_async_function_violation_names_the_overload(collect_all):
    @overload
    async def wrong_async(x: int) -> int: ...
    @overload
    async def wrong_async(x: str) -> str: ...
    async def wrong_async(x):
        return 1

    with pytest.raises(SpecViolationError, match=re.escape("(seed=3, overload wrong_async(x: str) -> str)")):
        await collect_all(exercise(wrong_async, n=4, seed=3))
