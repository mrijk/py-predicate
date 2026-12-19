from collections.abc import AsyncGenerator, AsyncIterable, AsyncIterator, Awaitable

import pytest
from more_itertools import first, take

from predicate import ge_p, generate_true, is_int_p
from predicate.spec.annotation import annotation_to_predicate
from predicate.spec.exercise import exercise
from predicate.spec.spec import InvalidSpecError, Spec, SpecViolationError


async def _drain(items):
    return [item async for item in items]


async def test_exercise_async_happy():
    async def adder(x: int, y: int) -> int:
        return x + y

    [((x, y), result)] = await _drain(exercise(adder, n=1))

    assert result == x + y


async def test_exercise_async_iterable_argument():
    # #315: no generator for AsyncIterable[T] / Awaitable[T]
    async def collect(xs: AsyncIterable[int]) -> list[int]:
        return [x async for x in xs]

    results = [result async for _, result in exercise(collect, n=5)]

    assert len(results) == 5
    assert all(isinstance(x, int) for result in results for x in result)


async def test_exercise_awaitable_argument():
    async def wait(x: Awaitable[int]) -> int:
        return await x

    results = [result async for _, result in exercise(wait, n=5)]

    assert len(results) == 5


async def test_generated_awaitable_can_be_awaited_twice():
    awaitable = first(generate_true(annotation_to_predicate(Awaitable[str])))

    assert await awaitable == await awaitable


async def test_generated_async_generator_items():
    values = take(5, generate_true(annotation_to_predicate(AsyncGenerator[str, None])))

    items = [[item async for item in value] for value in values]

    assert len(items) == 5
    assert any(items)
    assert all(isinstance(item, str) for value in items for item in value)


async def test_exercise_async_generator_function_items():
    async def count(n: int) -> AsyncIterator[int]:
        for i in range(min(n, 3)):
            yield i

    results = [result async for _, result in exercise(count, n=5)]

    assert len(results) == 5
    assert all(isinstance(result, list) for result in results)


async def test_exercise_async_generator_function_wrong_items():
    async def wrong(n: int) -> AsyncIterator[int]:
        yield "wrong"  # type: ignore[misc]  # the wrong item type is the point

    with pytest.raises(SpecViolationError, match="yielded"):
        [result async for _, result in exercise(wrong, n=3)]


async def test_exercise_async_with_spec():
    async def adder(x, y):
        return x + y

    spec: Spec = {"args": {"x": is_int_p, "y": is_int_p}, "ret": is_int_p}

    [((x, y), result)] = await _drain(exercise(adder, spec=spec, n=1))

    assert result == x + y


async def test_exercise_async_no_params():
    async def answer() -> int:
        return 42

    spec: Spec = {"args": {}, "ret": is_int_p}

    [((), result)] = await _drain(exercise(answer, spec=spec, n=1))

    assert result == 42


async def test_exercise_async_wrong_return():
    async def adder(x: int, y: int) -> int:
        return None  # type: ignore[return-value]

    with pytest.raises(SpecViolationError, match="None is not an instance of type int"):
        await _drain(exercise(adder))


async def test_exercise_async_function_no_annotation():
    async def dup(x):
        return x

    with pytest.raises(InvalidSpecError, match="Cannot derive spec for 'dup': missing return annotation"):
        await _drain(exercise(dup))


async def test_exercise_async_function_with_fn():
    async def max_int(x: int, y: int) -> int:
        return max(x, y)

    spec: Spec = {
        "args": {"x": is_int_p, "y": is_int_p},
        "ret": is_int_p,
        "fn": lambda x, y, ret: ret >= x and ret >= y,
    }

    [((x, y), result)] = await _drain(exercise(max_int, spec=spec, n=1))

    assert result == max(x, y)


async def test_exercise_async_function_with_fn_fail():
    async def max_int(x: int, y: int) -> int:
        return x if x >= y else y - 1  # wrong

    spec: Spec = {
        "args": {"x": is_int_p, "y": is_int_p},
        "ret": is_int_p,
        "fn": lambda x, y, ret: ret >= x and ret >= y,
    }

    with pytest.raises(SpecViolationError, match="^Not conform spec: fn constraint failed for inputs"):
        await _drain(exercise(max_int, spec=spec, n=100))


async def test_exercise_async_function_with_fn_p():
    async def max_int(x: int, y: int) -> int:
        return max(x, y)

    spec: Spec = {"args": {"x": is_int_p, "y": is_int_p}, "ret": is_int_p, "fn_p": lambda x, y: ge_p(x) & ge_p(y)}

    [((x, y), result)] = await _drain(exercise(max_int, spec=spec, n=1))

    assert result == max(x, y)


async def test_exercise_async_function_with_fn_p_fail():
    async def max_int(x: int, y: int) -> int:
        return x if x >= y else y - 1  # wrong

    spec: Spec = {"args": {"x": is_int_p, "y": is_int_p}, "ret": is_int_p, "fn_p": lambda x, y: ge_p(x) & ge_p(y)}

    with pytest.raises(SpecViolationError, match="^Not conform spec:"):
        await _drain(exercise(max_int, spec=spec, n=100))


async def test_exercise_async_raises_expected():
    async def fail(x):
        raise ValueError

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_int_p, "raises": (KeyError, ValueError)}

    [(_, error)] = await _drain(exercise(fail, spec=spec, n=1))

    assert type(error) is ValueError
