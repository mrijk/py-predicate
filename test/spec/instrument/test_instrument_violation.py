from collections.abc import Iterator
from contextlib import suppress
from unittest.mock import Mock

import pytest

from predicate import ge_p
from predicate.spec.instrument import Violation, instrument_function
from predicate.spec.spec import SpecViolationError

_MESSAGE = "Parameter predicate for parameter 'x' of function f failed. Reason: -1 is not greater or equal to 0"


def _identity(x: int) -> int:
    return x


def _negative(x: int) -> int:
    return -1


def _wrong_type[T](x: T) -> T:
    return "a"


def _raises_type_error(x: int) -> int:
    raise TypeError


def _yields_str() -> Iterator[int]:
    yield "a"


@pytest.mark.parametrize(
    "func, spec, call, kind, name",
    [
        pytest.param(_identity, {"args": {"x": ge_p(0)}}, lambda f: f(-1), "parameter", "x", id="parameter"),
        pytest.param(_identity, {"args": {}, "pre": lambda x: x > 0}, lambda f: f(-1), "pre", None, id="pre"),
        pytest.param(_negative, {"args": {}, "ret": ge_p(0)}, lambda f: f(1), "return", None, id="return"),
        pytest.param(_wrong_type, {"args": {}}, lambda f: f(1), "type_var", None, id="type_var"),
        pytest.param(_identity, {"args": {}, "fn": lambda x, ret: False}, lambda f: f(1), "fn", None, id="fn"),
        pytest.param(_identity, {"args": {}, "fn_p": lambda x: ge_p(100)}, lambda f: f(1), "fn_p", None, id="fn_p"),
        pytest.param(
            _raises_type_error, {"args": {}, "raises": ValueError}, lambda f: f(1), "exception", None, id="exception"
        ),
        pytest.param(_yields_str, {"args": {}}, lambda f: list(f()), "yield", None, id="yield"),
    ],
)
def test_on_error_receives_a_violation_of_the_kind_that_failed(func, spec, call, kind, name):
    on_error = Mock()
    f = instrument_function(func, spec, on_error=on_error)

    with suppress(TypeError):  # the exception case raises on purpose: only what on_error was given matters
        call(f)

    violation = on_error.call_args.args[0]
    assert isinstance(violation, Violation)
    assert (violation.kind, violation.name, violation.function) == (kind, name, func.__name__)


def test_violation_gives_the_reason_the_predicate_gave():
    on_error = Mock()

    def f(x: int) -> int:
        return x

    instrument_function(f, {"args": {"x": ge_p(0)}}, on_error=on_error)(-1)

    violation = on_error.call_args.args[0]
    assert violation.reason == "-1 is not greater or equal to 0"
    assert violation == _MESSAGE


def test_violation_equals_the_message_so_a_handler_expecting_a_str_keeps_working():
    on_error = Mock()

    def f(x: int) -> int:
        return x

    instrument_function(f, {"args": {"x": ge_p(0)}}, on_error=on_error)(-1)

    on_error.assert_called_once_with(_MESSAGE)


def test_default_on_error_raises_with_the_same_message():
    def f(x: int) -> int:
        return x

    with pytest.raises(SpecViolationError) as error:
        instrument_function(f, {"args": {"x": ge_p(0)}})(-1)

    assert str(error.value) == _MESSAGE
