from generator.generate_true.helpers import assert_generated_true
from predicate import all_p, intersects_p, is_int_p, is_subset_p, is_superset_p, keys_p, values_p


def test_generate_keys():
    assert_generated_true(keys_p(is_subset_p({"a", "b"})))
    assert_generated_true(keys_p(is_superset_p({"a", "b"})))
    assert_generated_true(keys_p(intersects_p({"a", "b"})))


def test_generate_values():
    assert_generated_true(values_p(all_p(is_int_p)))
