from generator.generate_false.helpers import assert_generated_false
from generator.generate_true.helpers import assert_generated_true
from helpers import exercise_predicate

from predicate import is_singleton_p
from predicate.explain import explain


def test_is_singleton_ok():
    assert is_singleton_p([1])
    assert is_singleton_p({"a"})
    assert is_singleton_p("x")


def test_is_singleton_fail():
    assert not is_singleton_p([])
    assert not is_singleton_p([1, 2])
    assert not is_singleton_p({1, 2})


def test_is_singleton_repr():
    assert repr(is_singleton_p) == "has_length_p(eq_p(1))"


def test_is_singleton_explain():
    expected = {"reason": "Expected length eq_p(1), actual: 0", "result": False}
    assert explain(is_singleton_p, []) == expected


def test_is_singleton_generate():
    assert_generated_true(is_singleton_p)
    assert_generated_false(is_singleton_p)


def test_is_singleton_exercise():
    exercise_predicate(is_singleton_p)
