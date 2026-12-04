from predicate import (
    all_p,
    eq_p,
    explain,
    has_length_p,
    intersects_p,
    is_int_p,
    is_subset_p,
    is_superset_p,
    keys_p,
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
