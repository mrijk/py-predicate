import sys
from functools import partial
from unittest.mock import Mock

import pytest

from predicate import ge_p, instrument_function
from predicate.spec.instrument import instrument


def _add(x: int, y: int) -> int:
    return x + y


class _Adder:
    def __call__(self, x: int) -> int:
        return x + 1


@pytest.mark.parametrize("f", [partial(_add, 1), _Adder()])
def test_instrument_callable_without_name(f):
    on_error = Mock()
    instrumented = instrument(on_error=on_error)(f)

    assert instrumented(2) == 3
    on_error.assert_not_called()


@pytest.mark.parametrize(
    "f, param, name",
    [
        (partial(_add, 1), "y", "_add"),
        (_Adder(), "x", "_Adder"),
    ],
)
def test_instrument_function_callable_without_name_reports_name(f, param, name):
    on_error = Mock()
    instrumented = instrument_function(f, {"args": {param: ge_p(0)}}, on_error=on_error)

    instrumented(-5)

    on_error.assert_called_once_with(
        f"Parameter predicate for parameter '{param}' of function {name} failed. Reason: -5 is not greater or equal to 0"
    )


def test_instrument_partial_leaves_module_function():
    instrument(partial(_add, 1))

    assert sys.modules[__name__]._add is _add
