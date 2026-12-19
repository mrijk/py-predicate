import re
from typing import Any

from predicate import (
    all_p,
    is_dict_of_p,
    is_dict_p,
    is_empty_p,
    is_int_p,
    is_str_p,
)
from predicate.spec.exercise import exercise
from predicate.spec.spec import Spec


def _snake(name: str, _pattern: re.Pattern[str] = re.compile("[a-z][A-Z]")) -> str:
    return _pattern.sub(lambda match: f"{match[0][0]}_{match[0][1]}", name)


def _callee(text: str, *, end: str = "\n") -> str:
    return text + end


def test_exercise_var_positional():
    def total(*xs: int) -> int:
        return sum(xs)

    assert list(exercise(total, n=3))


def test_exercise_positional_only():
    def double(x: int, /) -> int:
        return 2 * x

    assert list(exercise(double, n=3))


def test_exercise_positional_and_var_positional():
    def total(x: int, *xs: int, scale: int) -> int:
        return (x + sum(xs)) * scale

    assert list(exercise(total, n=3))


def test_exercise_var_positional_with_spec():
    def total(*xs):
        return sum(xs)

    spec: Spec = {"args": {"xs": all_p(is_int_p)}, "ret": is_int_p}

    assert list(exercise(total, spec=spec, n=3))


def test_exercise_var_keyword_annotation():
    def total(**kwargs: int) -> int:
        return sum(kwargs.values())

    assert list(exercise(total, n=3))


def test_exercise_var_keyword_defaults_to_no_keywords():
    # #306: **kwargs is usually forwarded to a callee that only takes a few keywords, so random names fail
    def proxy(text: str, **kwargs: Any) -> str:
        return _callee(text, **kwargs)

    calls = list(exercise(proxy, n=5))

    assert len(calls) == 5
    assert all(args[-1] == {} for args, _ in calls)


def test_exercise_var_keyword_named_in_spec():
    def total(**kwargs: int) -> int:
        return sum(kwargs.values())

    spec: Spec = {"args": {"kwargs": is_dict_p & (is_empty_p | is_dict_of_p((is_str_p, is_int_p)))}, "ret": is_int_p}

    assert any(args[-1] for args, _ in exercise(total, spec=spec, n=10))


def test_exercise_var_keyword_narrowed_in_spec():
    def total(**kwargs: int) -> int:
        return sum(kwargs.values())

    spec: Spec = {"args": {"kwargs": is_dict_p & is_empty_p}, "ret": is_int_p}

    assert len(list(exercise(total, spec=spec, n=5))) == 5


def test_exercise_unannotated_var_args():
    def f(x: int, *args, **kwargs) -> int:
        assert args == ()
        assert kwargs == {}
        return x

    assert len(list(exercise(f, n=3))) == 3


def test_exercise_skips_private_parameters_with_default():
    values = list(exercise(_snake, n=5))

    assert len(values) == 5
    assert all(len(args) == 1 for args, _ in values)  # only `name` is generated


def test_exercise_generates_private_parameter_without_default():
    def private(_x: int) -> int:
        return _x

    assert all(args for args, _ in exercise(private, n=3))
