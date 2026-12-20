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


def test_instrument_class_instruments_all_methods():
    class Calculator:
        def add(self, x: int, y: int) -> int:
            return x + y

        def negate(self, x: int) -> int:
            return -x

    instrument_class(Calculator)

    calc = Calculator()
    assert calc.add(3, 4) == 7
    assert calc.negate(5) == -5

    with pytest.raises(SpecViolationError, match="Parameter predicate"):
        calc.add(1, "bad")  # type: ignore[arg-type]


def test_instrument_class_with_pattern():
    class Service:
        def get_value(self, x: int) -> int:
            return x

        def set_value(self, x: int) -> int:
            return x

    instrument_class(Service, pattern="get_*")

    svc = Service()
    assert svc.get_value(1) == 1
    assert hasattr(svc.get_value, "__spec__")
    assert not hasattr(svc.set_value, "__spec__")


def test_instrument_class_on_error():
    on_error = Mock()

    class Foo:
        def bar(self, x: int) -> int:
            return x

    instrument_class(Foo, on_error=on_error)

    Foo().bar("oops")  # type: ignore[arg-type]

    on_error.assert_any_call(
        "Parameter predicate for parameter 'x' of function bar failed. Reason: oops is not an instance of type int"
    )


def test_instrument_decorator_on_class():
    @instrument
    class Calculator:
        def add(self, x: int, y: int) -> int:
            return x + y

    calc = Calculator()
    assert calc.add(1, 2) == 3

    with pytest.raises(SpecViolationError, match="Parameter predicate"):
        calc.add(1, "bad")  # type: ignore[arg-type]


def test_instrument_decorator_on_class_with_on_error():
    on_error = Mock()

    @instrument(on_error=on_error)
    class Foo:
        def bar(self, x: int) -> int:
            return x

    Foo().bar("oops")  # type: ignore[arg-type]

    on_error.assert_any_call(
        "Parameter predicate for parameter 'x' of function bar failed. Reason: oops is not an instance of type int"
    )


def test_instrument_class_skips_already_instrumented_method():
    # A method-level spec should take precedence; instrument_class must not double-wrap it.
    fn = create_autospec(lambda self, x, y, ret: True, return_value=True)

    @instrument
    class Calculator:
        @instrument({"args": {}, "fn": fn})
        def add(self, x: int, y: int) -> int:
            return x + y

        def negate(self, x: int) -> int:
            return -x

    calc = Calculator()
    calc.add(1, 2)

    assert fn.call_count == 1, "fn constraint must be called exactly once"

    with pytest.raises(SpecViolationError, match="Parameter predicate"):
        calc.negate("bad")  # type: ignore[arg-type]


def test_instrument_class_staticmethod():
    class C:
        @staticmethod
        def s(x: int) -> int:
            return x

    instrument_class(C)

    assert C().s(1) == 1
    assert C.s(1) == 1

    with pytest.raises(SpecViolationError, match="Parameter predicate"):
        C.s("bad")  # type: ignore[arg-type]


def test_instrument_class_classmethod():
    class C:
        @classmethod
        def c(cls, x: int) -> int:
            return "oops"  # type: ignore[return-value]

    instrument_class(C)

    with pytest.raises(SpecViolationError, match="Return predicate"):
        C.c(1)

    with pytest.raises(SpecViolationError, match="Return predicate"):
        C().c(1)
