"""Tests for compile_predicate."""

from predicate import (
    all_p,
    any_p,
    comp_p,
    compile_predicate,
    count_p,
    eq_p,
    ge_p,
    gt_p,
    has_key_p,
    has_length_p,
    is_empty_p,
    is_frozenset_of_p,
    is_int_p,
    is_list_of_p,
    is_not_empty_p,
    is_set_of_p,
    is_str_p,
    is_tuple_of_p,
    lt_p,
)
from predicate.result import unwrap


def test_compile_all():
    cp = unwrap(compile_predicate(all_p(gt_p(0))))
    assert cp([1, 2, 3])
    assert not cp([1, -1, 3])
    assert cp([])


def test_compile_all_nested():
    cp = unwrap(compile_predicate(all_p(gt_p(0) & lt_p(10))))
    assert cp([1, 2, 9])
    assert not cp([1, 10, 3])


def test_compile_any():
    cp = unwrap(compile_predicate(any_p(gt_p(0))))
    assert cp([0, 0, 1])
    assert not cp([0, -1, 0])
    assert not cp([])


def test_compile_any_nested():
    cp = unwrap(compile_predicate(any_p(gt_p(0) & lt_p(10))))
    assert cp([0, 5, 10])
    assert not cp([0, -1, 10])


def test_compile_list_of():
    cp = unwrap(compile_predicate(is_list_of_p(gt_p(0))))
    assert cp([1, 2, 3])
    assert not cp([1, -1, 3])
    assert cp([])
    assert not cp("not-a-list")
    assert not cp(42)


def test_compile_list_of_nested():
    cp = unwrap(compile_predicate(is_list_of_p(gt_p(0) & lt_p(10))))
    assert cp([1, 2, 9])
    assert not cp([1, 10, 3])
    assert not cp("not-a-list")


def test_compile_has_key():
    cp = unwrap(compile_predicate(has_key_p(eq_p("a"))))
    assert cp({"a": 1})
    assert cp({"a": 1, "b": 2})
    assert not cp({"b": 1})
    assert not cp({})


def test_compile_has_length():
    cp = unwrap(compile_predicate(has_length_p(eq_p(3))))
    assert cp([1, 2, 3])
    assert cp("abc")
    assert not cp([1, 2])
    assert not cp([])


def test_compile_is_empty():
    cp = unwrap(compile_predicate(is_empty_p))
    assert cp([])
    assert cp("")
    assert not cp([1])


def test_compile_is_not_empty():
    cp = unwrap(compile_predicate(is_not_empty_p))
    assert cp([1])
    assert cp("x")
    assert not cp([])


def test_compile_set_of():
    cp = unwrap(compile_predicate(is_set_of_p(gt_p(0))))
    assert cp({1, 2, 3})
    assert cp(set())
    assert not cp({1, -1, 3})
    assert not cp([1, 2, 3])
    assert not cp(42)


def test_compile_frozenset_of():
    cp = unwrap(compile_predicate(is_frozenset_of_p(gt_p(0))))
    assert cp(frozenset({1, 2, 3}))
    assert cp(frozenset())
    assert not cp(frozenset({1, -1, 3}))
    assert not cp({1, 2, 3})
    assert not cp(42)


def test_compile_set_of_nested():
    cp = unwrap(compile_predicate(is_set_of_p(gt_p(0) & lt_p(10))))
    assert cp({1, 2, 9})
    assert not cp({1, 10})
    assert not cp("not-a-set")


def test_compile_tuple_of():
    cp = unwrap(compile_predicate(is_tuple_of_p(is_int_p, is_str_p)))
    assert cp((1, "hello"))
    assert not cp((1, 2))
    assert not cp(("hello", "world"))
    assert not cp((1,))
    assert not cp((1, "hello", True))
    assert not cp([1, "hello"])
    assert not cp(None)


def test_compile_tuple_of_empty():
    cp = unwrap(compile_predicate(is_tuple_of_p()))
    assert cp(())
    assert not cp((1,))
    assert not cp([])
    assert not cp("")


def test_compile_tuple_of_nested():
    cp = unwrap(compile_predicate(is_tuple_of_p(gt_p(0) & lt_p(10), gt_p(100))))
    assert cp((5, 200))
    assert not cp((0, 200))
    assert not cp((5, 50))


def test_compile_comp():
    cp = unwrap(compile_predicate(comp_p(abs, gt_p(0))))
    assert cp(-1)
    assert cp(1)
    assert not cp(0)


def test_compile_comp_with_lambda():
    cp = unwrap(compile_predicate(comp_p(lambda x: x * 2, eq_p(10))))
    assert cp(5)
    assert not cp(4)


def test_compile_count():
    cp = unwrap(compile_predicate(count_p(gt_p(0), eq_p(2))))
    assert cp([1, 2, -1])  # exactly 2 positives
    assert not cp([1, 2, 3])  # 3 positives
    assert not cp([1, -1, -1])  # 1 positive


def test_compile_count_zero():
    cp = unwrap(compile_predicate(count_p(gt_p(0), eq_p(0))))
    assert cp([-1, -2])
    assert not cp([1, -1])


def test_compile_count_empty():
    cp = unwrap(compile_predicate(count_p(gt_p(0), eq_p(0))))
    assert cp([])


def test_compile_count_with_range_length():
    cp = unwrap(compile_predicate(count_p(gt_p(0), ge_p(2))))
    assert cp([1, 2, 3])
    assert cp([1, 2, -1])
    assert not cp([1, -1, -1])
