from collections.abc import AsyncGenerator, AsyncIterable, AsyncIterator, Awaitable

import pytest
from more_itertools import first, take

from predicate import ge_p, generate_true, is_int_p
from predicate.spec.annotation import annotation_to_predicate
from predicate.spec.exercise import exercise
from predicate.spec.spec import InvalidSpecError, Spec, SpecViolationError


async def test_exercise_async_happy(collect_all):
    async def adder(x: int, y: int) -> int:
        return x + y

    [((x, y), result)] = await collect_all(exercise(adder, n=1))

    assert result == x + y


async def test_exercise_async_iterable_argument():
    # #315: no generator for AsyncIterable[T] / Awaitable[T]
    async def collect(xs: AsyncIterable[int]) -> list[int]:
        return [x async for x in xs]

    results = [result async for _, result in exercise(collect, n=5)]  # n=5: sampling, one list could be empty

    assert len(results) == 5
    assert all(isinstance(x, int) for result in results for x in result)


async def test_exercise_awaitable_argument(collect_all):
    async def wait(x: Awaitable[int]) -> int:
        return await x

    [((awaitable,), result)] = await collect_all(exercise(wait, n=1))

    assert result == await awaitable


async def test_generated_awaitable_can_be_awaited_twice():
    awaitable = first(generate_true(annotation_to_predicate(Awaitable[str])))

    assert await awaitable == await awaitable


async def test_generated_async_generator_items():
    # Sampling on purpose: check the items of several generated generators
    values = take(5, generate_true(annotation_to_predicate(AsyncGenerator[str, None])))

    items = [[item async for item in value] for value in values]

    assert len(items) == 5
    assert any(items)
    assert all(isinstance(item, str) for value in items for item in value)


async def test_exercise_async_generator_function_items(collect_all):
    async def count(n: int) -> AsyncIterator[int]:
        for i in range(min(n, 3)):
            yield i

    [(_, result)] = await collect_all(exercise(count, n=1))

    assert isinstance(result, list)


async def test_exercise_async_generator_function_wrong_items(collect_all):
    async def wrong(n: int) -> AsyncIterator[int]:
        yield "wrong"  # type: ignore[misc]  # the wrong item type is the point

    with pytest.raises(SpecViolationError, match="yielded"):
        await collect_all(exercise(wrong, n=1))


async def test_exercise_async_with_spec(collect_all):
    async def adder(x, y):
        return x + y

    spec: Spec = {"args": {"x": is_int_p, "y": is_int_p}, "ret": is_int_p}

    [((x, y), result)] = await collect_all(exercise(adder, spec=spec, n=1))

    assert result == x + y


async def test_exercise_async_no_params(collect_all):
    async def answer() -> int:
        return 42

    spec: Spec = {"args": {}, "ret": is_int_p}

    [((), result)] = await collect_all(exercise(answer, spec=spec, n=1))

    assert result == 42


async def test_exercise_async_wrong_return(collect_all):
    async def adder(x: int, y: int) -> int:
        return None  # type: ignore[return-value]

    with pytest.raises(SpecViolationError, match="None is not an instance of type int"):
        await collect_all(exercise(adder))


async def test_exercise_async_function_no_annotation(collect_all):
    async def dup(x):
        return x

    with pytest.raises(InvalidSpecError, match="Cannot derive spec for 'dup': missing return annotation"):
        await collect_all(exercise(dup))


async def _max_int(x: int, y: int) -> int:
    return max(x, y)


async def _wrong_max_int(x: int, y: int) -> int:
    return x if x >= y else y - 1  # wrong


_FN = {"fn": lambda x, y, ret: ret >= x and ret >= y}
_FN_P = {"fn_p": lambda x, y: ge_p(x) & ge_p(y)}


@pytest.mark.parametrize("constraint", [pytest.param(_FN, id="fn"), pytest.param(_FN_P, id="fn_p")])
async def test_exercise_async_function_satisfies_constraint(constraint, collect_all):
    spec: Spec = {"args": {"x": is_int_p, "y": is_int_p}, "ret": is_int_p, **constraint}

    [((x, y), result)] = await collect_all(exercise(_max_int, spec=spec, n=1))

    assert result == max(x, y)


@pytest.mark.parametrize(
    "constraint, message",
    [
        pytest.param(_FN, "^Not conform spec: fn constraint failed for inputs", id="fn"),
        pytest.param(_FN_P, "^Not conform spec:", id="fn_p"),
    ],
)
async def test_exercise_async_function_violates_constraint(constraint, message, collect_all):
    spec: Spec = {"args": {"x": is_int_p, "y": is_int_p}, "ret": is_int_p, **constraint}

    with pytest.raises(SpecViolationError, match=message):
        await collect_all(exercise(_wrong_max_int, spec=spec, n=100))


async def test_exercise_async_raises_expected(collect_all):
    async def fail(x):
        raise ValueError

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_int_p, "raises": (KeyError, ValueError)}

    [(_, error)] = await collect_all(exercise(fail, spec=spec, n=1))

    assert type(error) is ValueError
