import asyncio

import pytest

from predicate import is_instrumentation_enabled, set_instrumentation
from predicate.spec.instrument import instrument
from predicate.spec.instrument.wrappers import enabled_from_environment
from predicate.spec.spec import SpecViolationError


@pytest.fixture
def instrumentation_off():
    set_instrumentation(False)
    yield
    set_instrumentation(True)


def test_instrumentation_enabled_by_default():
    assert is_instrumentation_enabled()


def test_instrumentation_disabled_skips_checks(instrumentation_off):
    @instrument
    def add(x: int, y: int) -> int:
        return x + y

    assert add(1.5, 1) == 2.5


def test_instrumentation_disabled_skips_checks_async(instrumentation_off):
    @instrument
    async def add(x: int, y: int) -> int:
        return x + y

    assert asyncio.run(add(1.5, 1)) == 2.5


@pytest.fixture
def instrumentation_restored():
    yield
    set_instrumentation(True)


@pytest.mark.usefixtures("instrumentation_restored")
def test_instrumentation_switch_is_checked_at_call_time():
    @instrument
    def add(x: int, y: int) -> int:
        return x + y

    set_instrumentation(False)
    assert add(1.5, 1) == 2.5

    set_instrumentation(True)
    with pytest.raises(SpecViolationError, match="Parameter predicate for parameter 'x' of function add failed"):
        add(1.5, 1)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, True),
        ("", True),
        ("1", True),
        ("yes", True),
        ("0", False),
        ("off", False),
        (" FALSE ", False),
        ("no", False),
    ],
)
def test_instrumentation_environment_variable(value, expected):
    assert enabled_from_environment(value) is expected
