from predicate.spec.instrument.api import instrument, instrument_module
from predicate.spec.instrument.checks import Violation
from predicate.spec.instrument.class_ import instrument_class
from predicate.spec.instrument.function import instrument_function, is_instrumented
from predicate.spec.instrument.wrappers import is_instrumentation_enabled, set_instrumentation

__all__ = [
    "Violation",
    "instrument",
    "instrument_class",
    "instrument_function",
    "instrument_module",
    "is_instrumentation_enabled",
    "is_instrumented",
    "set_instrumentation",
]
