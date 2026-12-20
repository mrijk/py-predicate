from unittest.mock import Mock, create_autospec

import pytest

from predicate import instrument_class
from predicate.spec.instrument import instrument
from predicate.spec.spec import SpecViolationError


class Adder:
    @instrument
    def add(self, x: int, y: int) -> int:
        return x + y


def test_instrument_method_ok():
    assert Adder().add(1, 2) == 3


def test_instrument_method_wrong_arg():
    with pytest.raises(SpecViolationError, match="Parameter predicate"):
        Adder().add(1, "not an int")  # type: ignore[arg-type]


def test_instrument_method_wrong_return():
    class BrokenAdder:
        @instrument
        def add(self, x: int, y: int) -> int:
            return "oops"  # type: ignore[return-value]

    with pytest.raises(SpecViolationError, match="Return predicate"):
        BrokenAdder().add(1, 2)


TARGETS = [pytest.param(lambda cls: cls, id="class"), pytest.param(lambda cls: cls(), id="instance")]


@pytest.fixture(
    params=[pytest.param(instrument_class, id="instrument_class"), pytest.param(instrument, id="decorator")]
)
def apply(request):
    return request.param


@pytest.fixture
def instrumented_calculator(apply):
    class Calculator:
        def add(self, x: int, y: int) -> int:
            return x + y

        def negate(self, x: int) -> int:
            return -x

    apply(Calculator)
    return Calculator()


def test_instrument_class_instruments_all_methods_accepts_valid_calls(instrumented_calculator):
    assert instrumented_calculator.add(3, 4) == 7
    assert instrumented_calculator.negate(5) == -5


@pytest.mark.parametrize("method, args", [("add", (1, "bad")), ("negate", ("bad",))])
def test_instrument_class_instruments_all_methods_rejects_invalid_arguments(instrumented_calculator, method, args):
    with pytest.raises(SpecViolationError, match="Parameter predicate"):
        getattr(instrumented_calculator, method)(*args)


@pytest.fixture
def service_with_get_pattern():
    class Service:
        def get_value(self, x: int) -> int:
            return x

        def set_value(self, x: int) -> int:
            return x

    instrument_class(Service, pattern="get_*")
    return Service()


def test_instrument_class_with_pattern_checks_matching_methods(service_with_get_pattern):
    assert service_with_get_pattern.get_value(1) == 1

    with pytest.raises(SpecViolationError, match="Parameter predicate for parameter 'x' of function get_value failed"):
        service_with_get_pattern.get_value("bad")


def test_instrument_class_with_pattern_leaves_other_methods_unchecked(service_with_get_pattern):
    assert service_with_get_pattern.set_value("bad") == "bad"


def test_instrument_class_on_error(apply):
    on_error = Mock()

    class Echo:
        def echo(self, x: int) -> int:
            return x

    apply(Echo, on_error=on_error)

    Echo().echo("oops")  # type: ignore[arg-type]

    on_error.assert_any_call(
        "Parameter predicate for parameter 'x' of function echo failed. Reason: oops is not an instance of type int"
    )


@pytest.fixture
def add_fn_constraint():
    # spy for the fn constraint of Calculator.add
    return create_autospec(lambda self, x, y, ret: True, return_value=True)


@pytest.fixture
def calculator_with_constrained_add(add_fn_constraint):
    @instrument
    class Calculator:
        @instrument({"args": {}, "fn": add_fn_constraint})
        def add(self, x: int, y: int) -> int:
            return x + y

        def negate(self, x: int) -> int:
            return -x

    return Calculator()


def test_instrument_class_does_not_double_wrap_instrumented_method(calculator_with_constrained_add, add_fn_constraint):
    # A method-level spec should take precedence; instrument_class must not double-wrap it.
    calculator_with_constrained_add.add(1, 2)

    assert add_fn_constraint.call_count == 1, "fn constraint must be called exactly once"


def test_instrument_class_instruments_other_methods_next_to_an_instrumented_one(calculator_with_constrained_add):
    with pytest.raises(SpecViolationError, match="Parameter predicate"):
        calculator_with_constrained_add.negate("bad")  # type: ignore[arg-type]


@pytest.fixture
def static_method_holder():
    class StaticMethodHolder:
        @staticmethod
        def s(x: int) -> int:
            return x

    instrument_class(StaticMethodHolder)
    return StaticMethodHolder


@pytest.mark.parametrize("target", TARGETS)
def test_instrument_class_staticmethod_accepts_valid_call(static_method_holder, target):
    assert target(static_method_holder).s(1) == 1


def test_instrument_class_staticmethod_rejects_invalid_argument(static_method_holder):
    with pytest.raises(SpecViolationError, match="Parameter predicate"):
        static_method_holder.s("bad")  # type: ignore[arg-type]


@pytest.mark.parametrize("target", TARGETS)
def test_instrument_class_classmethod_rejects_invalid_return(target):
    class ClassMethodHolder:
        @classmethod
        def c(cls, x: int) -> int:
            return "oops"  # type: ignore[return-value]

    instrument_class(ClassMethodHolder)

    with pytest.raises(SpecViolationError, match="Return predicate"):
        target(ClassMethodHolder).c(1)
