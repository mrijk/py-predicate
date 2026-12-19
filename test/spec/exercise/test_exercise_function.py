import ast
import asyncio
import datetime
import logging
import time
import types
from functools import partial
from typing import ForwardRef

import pytest

from predicate import (
    ge_p,
    is_int_p,
    is_str_p,
)
from predicate.list_of_predicate import is_list_of_p
from predicate.result import unwrap
from predicate.spec.exercise import exercise
from predicate.spec.exercise.function import get_spec_from_function_annotation
from predicate.spec.spec import InvalidSpecError, Spec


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


def test_exercise_happy():
    def adder(x, y):
        return x + y

    spec: Spec = {"args": {"x": is_int_p, "y": is_int_p}, "ret": is_int_p}

    result = list(exercise(adder, spec=spec))
    assert result


def test_exercise_no_param_happy():
    def adder():
        return 42

    spec: Spec = {"args": {}, "ret": is_int_p}

    result = list(exercise(adder, spec=spec))
    assert result


def test_exercise_lambda():
    a_lambda = lambda x: x  # noqa: E731

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_int_p}

    result = list(exercise(a_lambda, spec=spec))

    assert result


def test_exercise_partial_uses_wrapped_annotations():
    def add(x: int, y: int) -> int:
        return x + y

    result = list(exercise(partial(add, 1), n=3))

    assert len(result) == 3


def test_exercise_annotation_checks_elements():
    def head(xs: list[int]) -> int:
        return xs[0] if xs else 0

    spec = unwrap(get_spec_from_function_annotation(head))

    assert spec["args"]["xs"]([1, 2])
    assert not spec["args"]["xs"](["a"])


def test_exercise_constrained_element_spec():
    def total(xs: list[int]) -> int:
        return sum(xs)

    spec: Spec = {"args": {"xs": is_list_of_p(is_int_p & ge_p(0))}, "ret": ge_p(0)}

    assert list(exercise(total, spec=spec))


def test_exercise_element_spec_not_constrained_fail():
    def total(xs: list[int]) -> int:
        return sum(xs)

    spec: Spec = {"args": {"xs": is_list_of_p(is_str_p)}, "ret": is_int_p}

    with pytest.raises(InvalidSpecError, match="Spec predicate is not a constrained annotation"):
        list(exercise(total, spec=spec))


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
def test_exercise_stdlib_annotations(f):
    assert len(list(exercise(f, n=5))) == 5
