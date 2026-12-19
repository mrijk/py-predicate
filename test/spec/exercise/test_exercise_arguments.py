from inspect import signature

import pytest

from predicate import is_int_p
from predicate.spec.exercise.arguments import call_args, capture_old, generate_values
from predicate.spec.spec import InvalidSpecError


def test_generate_values_without_return_predicate():
    return_p, values = generate_values({"args": {"x": is_int_p}}, 3)

    assert return_p("anything")
    assert len(values) == 3


def test_capture_old_skips_arguments_that_are_not_generated():
    spec = {"args": {}, "snapshot": {"x": list, "missing": list}}

    assert capture_old(spec, {"x": [1]}) == {"x": [1]}


def _plain(a, b):
    pass


def _positional_only(a, /, b):
    pass


def _var_positional(*args):
    pass


def _var_keyword(**kwargs):
    pass


def _mixed(a, *args, **kwargs):
    pass


@pytest.mark.parametrize(
    "fn, value, expected",
    [
        pytest.param(_plain, {"a": 1, "b": 2}, ([1, 2], {}), id="leading parameters go positionally"),
        pytest.param(_positional_only, {"a": 1, "b": 2}, ([1, 2], {}), id="positional-only"),
        pytest.param(_var_positional, {"args": [1, 2]}, ([1, 2], {}), id="var positional is unpacked"),
        pytest.param(_var_keyword, {"kwargs": {"x": 1}}, ([], {"x": 1}), id="var keyword is unpacked"),
        pytest.param(_plain, {"b": 2}, ([], {"b": 2}), id="parameter after a gap goes by keyword"),
        pytest.param(
            _mixed,
            {"a": 1, "args": [2, 3], "kwargs": {"k": 4}},
            ([1, 2, 3], {"k": 4}),
            id="positional, *args, **kwargs",
        ),
    ],
)
def test_call_args(fn, value, expected):
    assert call_args(signature(fn), value) == expected


def test_generate_values_without_parameters_gives_empty_arguments():
    _, values = generate_values({"args": {}}, 2)

    assert values == [{}, {}]


def test_generate_values_satisfy_pre():
    _, values = generate_values({"args": {"x": is_int_p}, "pre": lambda x: x > 0}, 5)

    assert len(values) == 5
    assert all(value["x"] > 0 for value in values)


def test_generate_values_with_unsatisfiable_pre_is_invalid_spec():
    with pytest.raises(InvalidSpecError, match="Could not generate values satisfying pre"):
        generate_values({"args": {"x": is_int_p}, "pre": lambda x: False}, 1)
