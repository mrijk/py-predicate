import asyncio
from unittest.mock import Mock, create_autospec

import pytest

import predicate.spec.hints.signatures as signatures_module
from predicate import ge_p, instrument_function, is_instrumented, is_int_p, is_str_p
from predicate.result import unwrap
from predicate.spec.exercise import exercise
from predicate.spec.exercise.function import get_spec_from_function_annotation
from predicate.spec.instrument import instrument
from predicate.spec.spec import InvalidSpecError, SpecViolationError


def test_instrument_ok():
    from spec.test_functions.max_int_with_bug import max_int_with_bug

    max_int_with_bug(4, 3)


def test_instrument_wrong_parameter():
    from spec.test_functions.max_int_with_bug import max_int_with_bug

    with pytest.raises(
        SpecViolationError,
        match="Parameter predicate for parameter 'y' of function max_int_with_bug failed. Reason: False is not an instance of type int",
    ):
        max_int_with_bug(4, False)


def test_instrument_return_fails():
    from spec.test_functions.max_int_with_bug import max_int_with_bug

    with pytest.raises(
        SpecViolationError,
        match="Return predicate for function max_int_with_bug failed. Reason: 4 is not an instance of type int",
    ):
        max_int_with_bug(3, 4)


def test_instrument_using_func():
    from spec.test_functions.uses_max_int_with_bug import uses_max_int_with_bug

    with pytest.raises(
        SpecViolationError,
        match="Return predicate for function max_int_with_bug failed. Reason: 13 is not an instance of type int",
    ):
        uses_max_int_with_bug(3, 13)


def test_instrument_function_not_at_module_level():
    def local_func(x: int) -> int:
        return x

    spec = {"args": {"x": is_int_p}, "ret": is_int_p}
    wrapped = instrument_function(local_func, spec)
    assert wrapped(3) == 3


def test_instrument_validates_args_before_executing():
    body = Mock(return_value=0)

    @instrument
    def func_with_side_effect(x: int) -> int:
        return body(x)

    with pytest.raises(
        SpecViolationError, match="Parameter predicate for parameter 'x' of function func_with_side_effect failed"
    ):
        func_with_side_effect("not-an-int")

    body.assert_not_called()


def test_instrument_optional_ret():
    @instrument
    def add_one(x: int) -> int:
        return x + 1

    assert add_one(4) == 5


def test_instrument_fn_constraint_ok():
    @instrument({"args": {}, "fn": lambda x, y, ret: ret >= x and ret >= y})
    def max_int(x: int, y: int) -> int:
        return max(x, y)

    assert max_int(3, 7) == 7


def test_instrument_fn_constraint_fails():
    @instrument({"args": {}, "fn": lambda x, y, ret: ret >= x and ret >= y})
    def broken_max(x: int, y: int) -> int:
        return x  # always returns x, violates fn when y > x

    with pytest.raises(SpecViolationError, match="fn constraint for function broken_max failed"):
        broken_max(3, 7)


def test_instrument_fn_p_constraint_ok():
    @instrument({"args": {}, "fn_p": lambda x, y: ge_p(x + y)})
    def add(x: int, y: int) -> int:
        return x + y

    assert add(2, 3) == 5


def test_instrument_fn_p_constraint_fails():
    @instrument({"args": {}, "fn_p": lambda x, y: ge_p(x + y)})
    def bad_add(x: int, y: int) -> int:
        return x  # returns x instead of x+y

    with pytest.raises(SpecViolationError, match="fn_p constraint for function bad_add failed"):
        bad_add(2, 3)


def test_instrument_pre_ok():
    @instrument({"args": {}, "pre": lambda lo, hi: lo <= hi})
    def make_range(lo: int, hi: int) -> range:
        return range(lo, hi)

    assert make_range(1, 3) == range(1, 3)


def test_instrument_pre_fails_before_call():
    body = Mock()

    @instrument({"args": {}, "pre": lambda lo, hi: lo <= hi})
    def make_range(lo: int, hi: int) -> range:
        body(lo, hi)
        return range(lo, hi)

    with pytest.raises(SpecViolationError, match="pre condition for function make_range failed. Arguments: lo=3, hi=1"):
        make_range(3, 1)

    body.assert_not_called()


def test_instrument_decorator():
    @instrument
    def add(x: int, y: int) -> int:
        return x + y

    assert add(2, 3) == 5

    with pytest.raises(SpecViolationError, match="Parameter predicate for parameter 'x' of function add failed"):
        add("not-an-int", 3)


def test_instrument_async_ok():
    @instrument
    async def async_add(x: int, y: int) -> int:
        return x + y

    assert asyncio.run(async_add(2, 3)) == 5


def test_instrument_async_wrong_parameter():
    @instrument
    async def async_add(x: int, y: int) -> int:
        return x + y

    with pytest.raises(SpecViolationError, match="Parameter predicate for parameter 'x' of function async_add failed"):
        asyncio.run(async_add("not-an-int", 3))


def test_instrument_async_return_fails():
    @instrument
    async def async_bad(x: int, y: int) -> int:
        return "oops"  # type: ignore

    with pytest.raises(SpecViolationError, match="Return predicate for function async_bad failed"):
        asyncio.run(async_bad(2, 3))


def test_instrument_on_error_called_for_invalid_arg():
    on_error = Mock()

    @instrument(on_error=on_error)
    def f(x: int) -> int:
        return 0

    result = f("oops")

    on_error.assert_called_once()
    assert "Parameter predicate" in on_error.call_args.args[0]
    assert result == 0


def test_instrument_on_error_called_for_invalid_return():
    on_error = Mock()

    @instrument(on_error=on_error)
    def f(x: int) -> int:
        return "oops"  # type: ignore

    result = f(1)

    on_error.assert_called_once()
    assert "Return predicate" in on_error.call_args.args[0]
    assert result == "oops"


def test_instrument_on_error_with_spec():
    on_error = Mock()

    @instrument({"args": {}, "fn": lambda x, y, ret: ret >= x and ret >= y}, on_error=on_error)
    def broken_max(x: int, y: int) -> int:
        return x

    result = broken_max(3, 7)

    on_error.assert_called_once()
    assert "fn constraint" in on_error.call_args.args[0]
    assert result == 3


def test_instrument_fn_constraint_error_includes_arguments():
    @instrument({"args": {}, "fn": lambda x, y, ret: ret >= x and ret >= y})
    def broken_max(x: int, y: int) -> int:
        return x

    with pytest.raises(SpecViolationError, match=r"Arguments: x=3, y=7, ret=3"):
        broken_max(3, 7)


def test_instrument_function_not_double_wrapped():
    @instrument
    def f(x: int) -> int:
        return x

    wrapped_once = f
    instrument_function(f, {"args": {}})
    assert f is wrapped_once


def test_is_instrumented_true():
    @instrument
    def f(x: int) -> int:
        return x

    assert is_instrumented(f)


def test_is_instrumented_false():
    def f(x: int) -> int:
        return x

    assert not is_instrumented(f)


def test_instrument_raises_spec_violation():
    @instrument
    def double(x: int) -> int:
        return x * 2

    with pytest.raises(SpecViolationError, match="Parameter predicate for parameter 'x' of function double failed"):
        double("a")


def test_instrument_function_ret_name():
    @instrument({"args": {}, "fn": lambda x, ret, result: result == x, "ret_name": "result"})
    def r(x: int, ret: int) -> int:
        return ret

    assert r(1, 1) == 1
    with pytest.raises(SpecViolationError, match=r"Arguments: x=1, ret=2, result=2"):
        r(1, 2)


def _clash(x: int, ret: int) -> int:
    return x


def _reserved_old(x: int, old: int) -> int:
    return x


def _plain(x: int) -> int:
    return x


@pytest.mark.parametrize(
    "spec, func, message",
    [
        pytest.param({"args": {}, "fn": lambda x, ret: True}, _clash, "Parameter 'ret' clashes", id="ret_name"),
        pytest.param({"args": {}, "snapshot": {"old": len}}, _reserved_old, "Parameter 'old' is reserved", id="old"),
        pytest.param({"args": {}, "snapshot": {"z": len}}, _plain, "Snapshot parameter 'z' not in", id="unknown"),
    ],
)
def test_instrument_function_invalid_spec_fails_at_decoration(spec, func, message):
    with pytest.raises(InvalidSpecError, match=message):
        instrument(spec)(func)


def test_instrument_var_positional():
    @instrument
    def varargs(*args: int) -> int:
        return sum(args)

    assert varargs() == 0
    assert varargs(1, 2) == 3
    with pytest.raises(SpecViolationError, match="x is not an instance of type int"):
        varargs(1, "x")


def test_instrument_var_keyword():
    @instrument
    def varkwargs(**kwargs: int) -> int:
        return sum(kwargs.values())

    assert varkwargs() == 0
    assert varkwargs(a=1, b=2) == 3
    with pytest.raises(SpecViolationError, match="x is not an instance of type int"):
        varkwargs(a=1, b="x")


def test_instrument_signature_computed_once(monkeypatch):
    spy = create_autospec(signatures_module.signature, side_effect=signatures_module.signature)
    monkeypatch.setattr(signatures_module, "signature", spy)

    @instrument
    def add(x: int, y: int) -> int:
        return x + y

    add(0, 0)
    add(1, 1)
    add(2, 2)

    assert spy.call_count == 1


def test_postcondition_receives_snapshot_of_original_argument():
    @instrument(
        {
            "args": {},
            "snapshot": {"items": list},
            "fn": lambda items, ret, old: len(items) == len(old["items"]) + 1,
        }
    )
    def append_item(items: list[int]) -> None:
        items.append(42)

    items = [1, 2]

    result = append_item(items)

    assert result is None
    assert items == [1, 2, 42]


@pytest.mark.parametrize("f", [instrument_function, instrument])
def test_instrumenting_functions_can_be_exercised(f):
    # They give a function back for a callable object too, so they mustn't promise their argument's own type (F -> F):
    # exercise checks a type variable's binding (#258) and reported instrument_function for it
    # A generated spec can be invalid (a snapshot of a parameter that isn't there): that is reported when decorating
    spec = {**unwrap(get_spec_from_function_annotation(f)), "raises": InvalidSpecError}

    assert len(list(exercise(f, spec, n=5))) == 5


def test_fn_and_fn_p_both_failing_report_both():
    on_error = Mock()
    f = instrument_function(
        lambda x: x,
        {"args": {"x": is_int_p}, "fn": lambda x, ret: False, "fn_p": lambda x: is_int_p & ~is_int_p},
        on_error=on_error,
    )

    f(1)

    [fn_error, fn_p_error] = on_error.call_args_list
    assert "fn constraint" in fn_error.args[0]
    assert "fn_p constraint" in fn_p_error.args[0]


def test_fn_and_fn_p_both_failing_raise_spec_violation():
    f = instrument_function(
        lambda x: x, {"args": {"x": is_int_p}, "fn": lambda x, ret: False, "fn_p": lambda x: is_int_p & ~is_int_p}
    )
    with pytest.raises(SpecViolationError, match="fn constraint for function <lambda> failed"):
        f(1)


def test_invalid_argument_is_reported_before_snapshot_is_taken():
    @instrument({"args": {"items": is_str_p}, "snapshot": {"items": len}})
    def f(items):
        return items

    with pytest.raises(SpecViolationError, match="Parameter predicate for parameter 'items' of function f failed"):
        f(5)  # len(5) would raise a TypeError if the snapshot came first


def test_instrument_function_checks_typed_dict_spec_argument():
    # #283: exercise takes a Spec, a TypedDict, which is checked per key instead of with isinstance
    def double(x: int) -> int:
        return x * 2

    instrumented = instrument_function(exercise, {"args": {}})

    [((x,), result)] = instrumented(double, {"args": {}}, n=1)

    assert result == x * 2


def test_instrumented_function_exposes_the_enriched_spec():
    @instrument
    def f(x: int) -> int:
        return x

    spec = f.__predicate_spec__()

    assert spec["args"]["x"](1)
    assert not spec["args"]["x"]("a")
    assert spec["ret"](1)
