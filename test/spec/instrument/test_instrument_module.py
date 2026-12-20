import importlib
from unittest.mock import Mock

import pytest

from predicate.spec.instrument import instrument_module
from predicate.spec.spec import SpecViolationError


def _fresh_sample_module():
    import spec.test_functions.sample_module as sample_module

    importlib.reload(sample_module)
    return sample_module


def test_instrument_module_instruments_all_annotated_functions():
    sample_module = _fresh_sample_module()
    instrument_module(sample_module)

    assert sample_module.add(2, 3) == 5
    assert sample_module.greet("world") == "Hello, world"

    with pytest.raises(SpecViolationError, match="Parameter predicate for parameter 'x' of function add failed"):
        sample_module.add("oops", 3)

    with pytest.raises(SpecViolationError, match="Parameter predicate for parameter 'name' of function greet failed"):
        sample_module.greet(42)


def test_instrument_module_with_pattern():
    sample_module = _fresh_sample_module()
    instrument_module(sample_module, pattern="gr*")

    assert sample_module.add(2, 3) == 5  # not instrumented, no check

    with pytest.raises(SpecViolationError, match="Parameter predicate for parameter 'name' of function greet failed"):
        sample_module.greet(42)


def test_instrument_module_skips_unannotated_functions():
    sample_module = _fresh_sample_module()
    instrument_module(sample_module)

    assert sample_module.no_annotations("a", "b") == "ab"


def test_instrument_module_with_on_error():
    sample_module = _fresh_sample_module()
    on_error = Mock()
    instrument_module(sample_module, on_error=on_error)

    sample_module.greet(42)

    on_error.assert_called_once()
    assert "Parameter predicate for parameter 'name' of function greet failed" in on_error.call_args.args[0]
