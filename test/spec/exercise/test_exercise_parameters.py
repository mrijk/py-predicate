import re
from typing import Any
from unittest.mock import create_autospec

from predicate import all_p, is_dict_of_p, is_dict_p, is_empty_p, is_int_p, is_str_p
from predicate.spec.exercise import exercise
from predicate.spec.spec import Spec


async def test_exercise_var_positional(collect_all):
    def total(*xs: int) -> int:
        return sum(xs)

    calls = await collect_all(exercise(total, n=5))  # n=5: sampling, a single call may get no varargs

    assert calls
    assert all(result == sum(xs) for (xs,), result in calls)


async def test_exercise_positional_only(collect_all):
    def double(x: int, /) -> int:
        return 2 * x

    calls = await collect_all(exercise(double, n=5))  # n=5: sampling, the first value is the boundary 0

    assert calls
    assert all(result == 2 * x for (x,), result in calls)


async def test_exercise_positional_and_var_positional(collect_all):
    def total(x: int, *xs: int, scale: int) -> int:
        return (x + sum(xs)) * scale

    calls = await collect_all(exercise(total, n=5))  # n=5: sampling, a single call may get no varargs

    assert calls
    assert all(result == (x + sum(xs)) * scale for (x, xs, scale), result in calls)


async def test_exercise_var_positional_with_spec(collect_all):
    def total(*xs):
        return sum(xs)

    spec: Spec = {"args": {"xs": all_p(is_int_p)}, "ret": is_int_p}

    calls = await collect_all(exercise(total, spec=spec, n=5))  # n=5: sampling, a single call may get no varargs

    assert calls
    assert all(result == sum(xs) for (xs,), result in calls)


def sum_keyword_values(**kwargs: int) -> int:
    return sum(kwargs.values())


async def test_exercise_var_keyword_annotation(collect_all):
    calls = await collect_all(exercise(sum_keyword_values, n=5))

    assert calls
    assert all(result == sum(kwargs.values()) for (kwargs,), result in calls)


async def test_exercise_var_keyword_defaults_to_no_keywords(collect_all):
    # #306: **kwargs is usually forwarded to a callee that only takes a few keywords, so random names fail
    def callee(text: str, *, end: str = "\n") -> str:
        return text + end

    def proxy(text: str, **kwargs: Any) -> str:
        return callee(text, **kwargs)

    [(args, _)] = await collect_all(exercise(proxy, n=1))

    assert args[-1] == {}


is_kwargs_type_p = is_dict_p & (is_empty_p | is_dict_of_p((is_str_p, is_int_p)))


async def test_exercise_var_keyword_named_in_spec(collect_all):
    spec: Spec = {"args": {"kwargs": is_kwargs_type_p}, "ret": is_int_p}

    calls = await collect_all(exercise(sum_keyword_values, spec=spec, n=10))

    assert any(args[-1] for args, _ in calls)


async def test_exercise_var_keyword_narrowed_in_spec(collect_all):
    spec: Spec = {"args": {"kwargs": is_dict_p & is_empty_p}, "ret": is_int_p}

    [((kwargs,), result)] = await collect_all(exercise(sum_keyword_values, spec=spec, n=1))

    assert kwargs == {}
    assert result == 0


async def test_exercise_unannotated_var_args(collect_all):
    def f(x: int, *args, **kwargs) -> int:
        return x

    spy = create_autospec(f, side_effect=f)

    [((x,), _)] = await collect_all(exercise(spy, n=1))

    spy.assert_called_once_with(x)  # no varargs or keywords were passed


async def test_exercise_skips_private_parameters_with_default(collect_all):
    def snake(name: str, _pattern: re.Pattern[str] = re.compile("[a-z][A-Z]")) -> str:
        return _pattern.sub(lambda match: f"{match[0][0]}_{match[0][1]}", name)

    spy = create_autospec(snake, side_effect=snake)

    [((name,), _)] = await collect_all(exercise(spy, n=1))

    spy.assert_called_once_with(name)  # `_pattern` keeps its default


async def test_exercise_generates_private_parameter_without_default(collect_all):
    def private(_x: int) -> int:
        return _x

    [(args, _)] = await collect_all(exercise(private, n=1))

    assert len(args) == 1
