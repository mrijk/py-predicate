import ast
import asyncio
import datetime
import logging
import time
import types
from functools import partial
from typing import ForwardRef

import pytest

from predicate import ge_p, is_int_p
from predicate.list_of_predicate import is_list_of_p
from predicate.spec.exercise import exercise
from predicate.spec.spec import Spec


async def test_exercise_happy(collect_all):
    def adder(x, y):
        return x + y

    spec: Spec = {"args": {"x": is_int_p, "y": is_int_p}, "ret": is_int_p}

    calls = await collect_all(exercise(adder, spec=spec, n=5))  # n=5: sampling, the first call gets 0 and 0

    assert calls
    assert all(result == x + y for (x, y), result in calls)


async def test_exercise_no_param_happy(collect_all):
    def answer():
        return 42

    spec: Spec = {"args": {}, "ret": is_int_p}

    [(_, result)] = await collect_all(exercise(answer, spec=spec, n=1))

    assert result == 42


async def test_exercise_lambda(collect_all):
    a_lambda = lambda x: x  # noqa: E731

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_int_p}

    calls = await collect_all(exercise(a_lambda, spec=spec, n=5))  # n=5: sampling, the first call gets 0

    assert calls
    assert all(result == x for (x,), result in calls)


async def test_exercise_partial_uses_wrapped_annotations(collect_all):
    def add(x: int, y: int) -> int:
        return x + y

    calls = await collect_all(exercise(partial(add, 1), n=5))  # n=5: sampling, the first call gets 0

    assert calls
    assert all(result == 1 + y for (y,), result in calls)


async def test_exercise_constrained_element_spec(collect_all):
    def total(xs: list[int]) -> int:
        return sum(xs)

    spec: Spec = {"args": {"xs": is_list_of_p(is_int_p & ge_p(0))}, "ret": ge_p(0)}

    calls = await collect_all(exercise(total, spec=spec, n=10))  # n=10: sampling, the first list is empty

    assert any(xs for (xs,), _ in calls)
    assert all(x >= 0 for (xs,), _ in calls for x in xs)


# Each of these has a stdlib type in its annotations, which exercise has to be able to generate
def _is_running(loop: asyncio.AbstractEventLoop) -> bool:
    return loop.is_running()


def _message(record: logging.LogRecord) -> str:
    return record.getMessage()


def _signature_args(node: ast.FunctionDef) -> int:
    return len(node.args.args)


def _dump(node: ast.AST) -> str:
    return ast.dump(node)


def _length(r: range) -> int:
    return len(r)


def _ref_name(ref: ForwardRef) -> str:
    return ref.__forward_arg__


def _code_name(c: types.CodeType) -> str:
    return c.co_name


def _exception_name(e: BaseException) -> str:
    return type(e).__name__


def _offset(tz: datetime.tzinfo) -> datetime.timedelta | None:
    return datetime.datetime(2024, 1, 1, tzinfo=tz).utcoffset()


def _year(t: time.struct_time) -> str:
    return time.strftime("%Y", t)


def _width(s: slice) -> int:
    return len(range(100)[s])


@pytest.mark.parametrize(
    "f",
    [
        _width,
        _year,
        _offset,
        _exception_name,
        _code_name,
        _ref_name,
        _length,
        _dump,
        _signature_args,
        _message,
        _is_running,
    ],
)
async def test_exercise_stdlib_annotations(f, collect_all):
    assert len(await collect_all(exercise(f, n=5))) == 5  # generating and calling without error is the check


class _Counter:
    def __init__(self):
        self.step = 10

    def add(self, x: int) -> int:
        return x + self.step

    @classmethod
    def identity(cls, x: int) -> int:
        return x

    @staticmethod
    def negate(x: int) -> int:
        return -x

    async def add_async(self, x: int) -> int:
        return x + self.step

    def items(self, x: int):
        yield x


@pytest.mark.parametrize(
    "method, expected",
    [
        pytest.param(_Counter().add, lambda x: x + 10, id="bound_method"),
        pytest.param(_Counter().add_async, lambda x: x + 10, id="async_bound_method"),
        pytest.param(_Counter.identity, lambda x: x, id="classmethod"),
        pytest.param(_Counter().identity, lambda x: x, id="classmethod_on_instance"),
        pytest.param(_Counter.negate, lambda x: -x, id="staticmethod"),
    ],
)
async def test_exercise_method(method, expected, collect_all):
    # #511: a bound method has its self (or cls) bound, so only the other parameters are generated
    calls = await collect_all(exercise(method, n=5))

    assert calls
    assert all(result == expected(x) for (x,), result in calls)


async def test_exercise_bound_method_with_spec(collect_all):
    spec: Spec = {"args": {"x": is_int_p}, "ret": is_int_p}

    calls = await collect_all(exercise(_Counter().add, spec=spec, n=5))

    assert calls
    assert all(result == x + 10 for (x,), result in calls)


async def test_exercise_bound_generator_method(collect_all):
    calls = await collect_all(exercise(_Counter().items, n=5))

    assert calls
    assert all(items == [x] for (x,), items in calls)
