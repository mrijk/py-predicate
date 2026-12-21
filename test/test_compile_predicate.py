"""Tests for compile_predicate."""

from predicate import (
    always_false_p,
    always_true_p,
    compile_predicate,
    eq_p,
    fn_p,
    ge_le_p,
    ge_lt_p,
    ge_p,
    gt_le_p,
    gt_lt_p,
    gt_p,
    in_p,
    is_bool_p,
    is_close_p,
    is_falsy_p,
    is_int_p,
    is_none_p,
    is_not_none_p,
    is_str_p,
    is_truthy_p,
    le_p,
    lt_p,
    ne_p,
    not_in_p,
    optimize,
    regex_p,
    try_compile_predicate,
)
from predicate.compile_predicate import CompiledPredicate
from predicate.named_predicate import NamedPredicate
from predicate.result import Error, unwrap


def test_compile_returns_compiled_predicate():
    cp = unwrap(compile_predicate(eq_p(1)))
    assert isinstance(cp, CompiledPredicate)


def test_compile_eq():
    cp = unwrap(compile_predicate(eq_p(42)))
    assert cp(42)
    assert not cp(0)


def test_compile_ne():
    cp = unwrap(compile_predicate(ne_p(42)))
    assert cp(0)
    assert not cp(42)


def test_compile_gt():
    cp = unwrap(compile_predicate(gt_p(0)))
    assert cp(1)
    assert not cp(0)
    assert not cp(-1)


def test_compile_ge():
    cp = unwrap(compile_predicate(ge_p(0)))
    assert cp(0)
    assert cp(1)
    assert not cp(-1)


def test_compile_lt():
    cp = unwrap(compile_predicate(lt_p(10)))
    assert cp(9)
    assert not cp(10)


def test_compile_le():
    cp = unwrap(compile_predicate(le_p(10)))
    assert cp(10)
    assert cp(9)
    assert not cp(11)


def test_compile_is_none():
    cp = unwrap(compile_predicate(is_none_p))
    assert cp(None)
    assert not cp(0)
    assert not cp(False)


def test_compile_is_not_none():
    cp = unwrap(compile_predicate(is_not_none_p))
    assert cp(0)
    assert cp(False)
    assert not cp(None)


def test_compile_is_truthy():
    cp = unwrap(compile_predicate(is_truthy_p))
    assert cp(1)
    assert cp("x")
    assert not cp(0)
    assert not cp("")


def test_compile_is_falsy():
    cp = unwrap(compile_predicate(is_falsy_p))
    assert cp(0)
    assert cp("")
    assert not cp(1)
    assert not cp("x")


def test_compile_in():
    cp = unwrap(compile_predicate(in_p({1, 2, 3})))
    assert cp(1)
    assert cp(3)
    assert not cp(4)


def test_compile_not_in():
    cp = unwrap(compile_predicate(not_in_p({1, 2, 3})))
    assert cp(4)
    assert not cp(1)


def test_compile_ge_le():
    cp = unwrap(compile_predicate(ge_le_p(0, 10)))
    assert cp(0)
    assert cp(5)
    assert cp(10)
    assert not cp(-1)
    assert not cp(11)


def test_compile_ge_lt():
    cp = unwrap(compile_predicate(ge_lt_p(0, 10)))
    assert cp(0)
    assert cp(9)
    assert not cp(10)


def test_compile_gt_le():
    cp = unwrap(compile_predicate(gt_le_p(0, 10)))
    assert cp(1)
    assert cp(10)
    assert not cp(0)


def test_compile_gt_lt():
    cp = unwrap(compile_predicate(gt_lt_p(0, 10)))
    assert cp(1)
    assert cp(9)
    assert not cp(0)
    assert not cp(10)


def test_compile_is_instance_int():
    cp = unwrap(compile_predicate(is_int_p))
    assert cp(1)
    assert not cp("x")


def test_compile_is_instance_preserves_bool_int_semantics():
    """is_int_p should return False for bool values (non-standard but intentional)."""
    cp = unwrap(compile_predicate(is_int_p))
    assert not cp(True)
    assert not cp(False)


def test_compile_is_instance_str():
    cp = unwrap(compile_predicate(is_str_p))
    assert cp("hello")
    assert not cp(1)


def test_compile_is_bool():
    cp = unwrap(compile_predicate(is_bool_p))
    assert cp(True)
    assert not cp(1)


def test_compile_and():
    cp = unwrap(compile_predicate(gt_p(0) & lt_p(10)))
    assert cp(5)
    assert not cp(0)
    assert not cp(10)


def test_compile_or():
    cp = unwrap(compile_predicate(eq_p(1) | eq_p(2)))
    assert cp(1)
    assert cp(2)
    assert not cp(3)


def test_compile_not():
    cp = unwrap(compile_predicate(~gt_p(0)))
    assert cp(0)
    assert cp(-1)
    assert not cp(1)


def test_compile_xor():
    cp = unwrap(compile_predicate(eq_p(1) ^ eq_p(2)))
    assert cp(1)
    assert cp(2)
    assert not cp(3)


def test_compile_xor_both_true_is_false():
    # Both sides true at once: this predicate is always false for a single int value
    # but we can construct a logical case: eq_p(1) ^ eq_p(1)
    cp = unwrap(compile_predicate(eq_p(1) ^ eq_p(1)))
    assert not cp(1)
    assert not cp(0)


def test_compile_nested_and_or():
    cp = unwrap(compile_predicate((gt_p(0) & le_p(5)) | (gt_p(10) & le_p(15))))
    assert cp(3)
    assert cp(12)
    assert not cp(0)
    assert not cp(7)


def test_compile_optimize_then_compile():
    p = optimize(ge_p(0) & le_p(10))
    cp = unwrap(compile_predicate(p))
    assert cp(5)
    assert not cp(11)


def test_compile_named_true():
    cp = unwrap(compile_predicate(NamedPredicate(name="p", v=True)))
    assert cp(0)
    assert cp(None)
    assert cp("anything")


def test_compile_named_false():
    cp = unwrap(compile_predicate(NamedPredicate(name="p", v=False)))
    assert not cp(0)
    assert not cp(None)


def test_compile_is_close():
    cp = unwrap(compile_predicate(is_close_p(1.0)))
    assert cp(1.0)
    assert cp(1.0 + 1e-10)
    assert not cp(1.1)


def test_compile_is_close_abs_tol():
    cp = unwrap(compile_predicate(is_close_p(0.0, abs_tol=0.01)))
    assert cp(0.005)
    assert not cp(0.02)


def test_compile_fn_raises():
    assert isinstance(compile_predicate(fn_p(lambda x: x > 0)), Error)


def test_compile_regex_raises():
    assert isinstance(compile_predicate(regex_p(r"\d+")), Error)


def test_compile_always_true():
    cp = unwrap(compile_predicate(always_true_p))
    assert cp(0)
    assert cp(None)
    assert cp("anything")


def test_compile_always_false():
    cp = unwrap(compile_predicate(always_false_p))
    assert not cp(0)
    assert not cp(None)
    assert not cp("anything")


def test_try_compile_compilable():
    p = gt_p(0) & lt_p(10)
    cp = try_compile_predicate(p)
    assert isinstance(cp, CompiledPredicate)
    assert cp(5)


def test_try_compile_non_compilable_returns_original():
    p = fn_p(lambda x: x > 0)
    result = try_compile_predicate(p)
    assert result is p


def test_compiled_repr_delegates():
    p = gt_p(0) & lt_p(10)
    cp = unwrap(compile_predicate(p))
    assert repr(cp) == repr(p)


def test_compiled_count_delegates():
    p = gt_p(0) & lt_p(10)
    cp = unwrap(compile_predicate(p))
    assert cp.count == p.count


def test_compiled_contains_delegates():
    inner = gt_p(0)
    p = inner & lt_p(10)
    cp = unwrap(compile_predicate(p))
    assert inner in cp


def test_compiled_explain_failure_delegates():
    p = gt_p(0)
    cp = unwrap(compile_predicate(p))
    assert cp.explain_failure(-1) == p.explain_failure(-1)


def test_compiled_eq_based_on_wrapped_predicate():
    p = gt_p(0)
    cp1 = unwrap(compile_predicate(p))
    cp2 = unwrap(compile_predicate(p))
    assert cp1 == cp2
