import pytest
from generator.generate_false.helpers import assert_generated_false
from generator.generate_true.helpers import assert_generated_true

from predicate import (
    all_p,
    all_values_p,
    eq_p,
    explain,
    has_any_key_p,
    has_item_p,
    has_items_p,
    has_keys_p,
    has_length_p,
    has_unique_values_p,
    has_value_p,
    intersects_p,
    is_int_p,
    is_sub_dict_of_p,
    is_subset_p,
    is_super_dict_of_p,
    is_superset_p,
    items_p,
    keys_p,
    only_keys_p,
    optional_keys_p,
    required_keys_p,
    same_keys_as_p,
    values_p,
)


def test_keys_p():
    pred = keys_p(is_subset_p({"a", "b"}))
    assert pred({"a": 1})
    assert pred({})
    assert not pred({"c": 1})


def test_keys_p_recipes():
    assert keys_p(is_superset_p({"a", "b"}))({"a": 1, "b": 2, "c": 3})
    assert not keys_p(is_superset_p({"a", "b"}))({"a": 1})
    assert keys_p(intersects_p({"a", "z"}))({"a": 1})
    assert keys_p(eq_p({"a"}))({"a": 1})
    assert not keys_p(eq_p({"a"}))({"a": 1, "b": 2})


def test_values_p():
    pred = values_p(all_p(is_int_p))
    assert pred({"a": 1, "b": 2})
    assert not pred({"a": 1, "b": "x"})
    assert values_p(has_length_p(eq_p(2)))({"a": 1, "b": 1})


def test_repr():
    assert repr(keys_p(is_subset_p({"a"}))) == "keys_p(is_subset_p({'a'}))"
    assert repr(values_p(all_p(is_int_p))).startswith("values_p(")


def test_explain():
    assert "do not satisfy" in explain(keys_p(is_subset_p({"a"})), {"b": 1})["reason"]
    assert "do not satisfy" in explain(values_p(all_p(is_int_p)), {"b": "x"})["reason"]


def test_has_keys_p():
    assert has_keys_p("a", "b")({"a": 1, "b": 2, "c": 3})
    assert not has_keys_p("a", "b")({"a": 1})


def test_has_any_key_p():
    assert has_any_key_p("a", "z")({"a": 1})
    assert not has_any_key_p("a", "z")({"b": 1})


def test_only_keys_p():
    assert only_keys_p("a", "b")({"a": 1})
    assert not only_keys_p("a", "b")({"a": 1, "c": 2})


@pytest.mark.parametrize("predicate", [required_keys_p("a", optional=("b",)), optional_keys_p("b", required=("a",))])
def test_required_optional_keys_p(predicate):
    assert predicate({"a": 1})
    assert predicate({"a": 1, "b": 2})
    assert not predicate({"b": 2})
    assert not predicate({"a": 1, "c": 3})


def test_same_keys_as_p():
    assert same_keys_as_p({"a": 1, "b": 2})({"b": 0, "a": 0})
    assert not same_keys_as_p({"a": 1})({"a": 1, "b": 2})


@pytest.mark.parametrize(
    "predicate",
    [
        has_keys_p("a", "b"),
        has_any_key_p("a", "b"),
        only_keys_p("a", "b"),
        required_keys_p("a", optional=("b",)),
        has_value_p(is_int_p),
        all_values_p(is_int_p),
        has_unique_values_p(),
        has_items_p({"a": 1, "b": 2}),
        is_sub_dict_of_p({"a": 1, "b": 2}),
    ],
)
def test_generate_convenience(predicate):
    assert_generated_true(predicate)
    assert_generated_false(predicate)


def test_has_value_p():
    assert has_value_p(is_int_p)({"a": "x", "b": 1})
    assert not has_value_p(is_int_p)({"a": "x"})


def test_all_values_p():
    assert all_values_p(is_int_p)({"a": 1, "b": 2})
    assert not all_values_p(is_int_p)({"a": 1, "b": "x"})


def test_has_unique_values_p():
    assert has_unique_values_p()({"a": 1, "b": 2})
    assert not has_unique_values_p()({"a": 1, "b": 1})


def test_items_p():
    pred = items_p(is_superset_p({("a", 1)}))
    assert pred({"a": 1, "b": 2})
    assert not pred({"a": 2})
    assert "do not satisfy" in explain(pred, {"a": 2})["reason"]
    assert repr(pred).startswith("items_p(")


def test_has_item_p():
    assert has_item_p("a", is_int_p)({"a": 1})
    assert not has_item_p("a", is_int_p)({"a": "x"})
    assert not has_item_p("a", is_int_p)({"b": 1})


def test_has_items_p():
    assert has_items_p({"a": 1, "b": 2})({"a": 1, "b": 2, "c": 3})
    assert not has_items_p({"a": 1, "b": 2})({"a": 1, "b": 3})
    assert is_super_dict_of_p({"a": 1})({"a": 1, "b": 2})


def test_is_sub_dict_of_p():
    assert is_sub_dict_of_p({"a": 1, "b": 2})({"a": 1})
    assert is_sub_dict_of_p({"a": 1, "b": 2})({})
    assert not is_sub_dict_of_p({"a": 1, "b": 2})({"a": 2})
    assert not is_sub_dict_of_p({"a": 1})({"a": 1, "c": 3})


@pytest.mark.parametrize(
    "predicate", [keys_p(is_subset_p({1})), values_p(all_p(is_int_p)), items_p(is_subset_p({(1, 1)}))]
)
def test_non_mapping_is_false(predicate):
    assert not predicate([1])
    assert not predicate(None)
    assert "not an instance of a Mapping" in explain(predicate, [1])["reason"]
