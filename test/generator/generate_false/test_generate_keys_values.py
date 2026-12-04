import pytest

from generator.generate_false.helpers import assert_generated_false
from predicate import all_p, eq_p, is_int_p, is_subset_p, is_superset_p, keys_p, values_p


def test_generate_false_keys():
    assert_generated_false(keys_p(is_subset_p({"a", "b"})))
    assert_generated_false(keys_p(is_superset_p({"a", "b"})))


def test_generate_false_values():
    assert_generated_false(values_p(all_p(is_int_p)))


def test_generate_false_keys_eq_set():
    assert_generated_false(keys_p(eq_p({"a", "b"})))
    assert_generated_false(keys_p(eq_p(set())))


@pytest.mark.parametrize("value", [{"a"}, frozenset({1}), set(), (1, 2), [1], {"a": 1}, None, b"x"])
def test_generate_false_eq_container(value):
    assert_generated_false(eq_p(value))
