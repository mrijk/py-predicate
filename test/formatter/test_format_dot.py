import pytest

from predicate import (
    all_p,
    always_false_p,
    always_true_p,
    any_p,
    comp_p,
    count_p,
    eq_p,
    exactly_n,
    exactly_one_p,
    fn_p,
    ge_le_p,
    ge_lt_p,
    ge_p,
    gt_le_p,
    gt_lt_p,
    gt_p,
    has_key_p,
    has_length_p,
    has_path_p,
    in_p,
    is_close_p,
    is_dict_of_p,
    is_falsy_p,
    is_frozendict_of_p,
    is_frozenset_of_p,
    is_instance_p,
    is_list_of_p,
    is_list_p,
    is_none_p,
    is_not_none_p,
    is_same_p,
    is_set_of_p,
    is_str_p,
    is_subclass_p,
    is_truthy_p,
    is_tuple_of_p,
    items_p,
    juxt_p,
    keys_p,
    lazy_p,
    le_p,
    lt_p,
    match_p,
    ne_p,
    not_in_p,
    optional,
    plus,
    reduce_p,
    regex_p,
    repeat,
    star,
    tee_p,
    to_dot,
    values_p,
)
from predicate.formatter.format_dot import render
from predicate.implies import Implies
from predicate.named_predicate import NamedPredicate
from predicate.result import Error
from predicate.set_predicates import intersects_p, is_real_subset_p, is_real_superset_p, is_subset_p, is_superset_p
from predicate.standard_predicates import (
    is_int_p,
    root_p,
    this_p,
)


@pytest.mark.parametrize(
    ["predicate", "label"],
    [
        pytest.param(always_false_p, "label=false", id="always_false"),
        pytest.param(always_true_p, "label=true", id="always_true"),
        pytest.param(is_falsy_p, "label=falsy", id="falsy"),
        pytest.param(is_truthy_p, "label=truthy", id="truthy"),
        pytest.param(intersects_p({1, 2, 3}), 'label="x ∩ {1, 2, 3} ≠ ∅"', id="intersects"),
        pytest.param(is_subset_p({1, 2, 3}), 'label="x ⊆ {1, 2, 3}"', id="subset"),
        pytest.param(is_real_subset_p({1, 2, 3}), 'label="x ⊂ {1, 2, 3}"', id="real_subset"),
        pytest.param(is_superset_p({1, 2, 3}), 'label="x ⊇ {1, 2, 3}"', id="superset"),
        pytest.param(is_real_superset_p({1, 2, 3}), 'label="x ⊃ {1, 2, 3}"', id="real_superset"),
        pytest.param(always_true_p & always_false_p, 'label="∧"', id="and"),
        pytest.param(always_true_p | always_false_p, 'label="∨"', id="or"),
        pytest.param(always_true_p ^ always_false_p, 'label="⊻"', id="xor"),
        pytest.param(all_p(predicate=always_true_p), 'label="∀"', id="all"),
        pytest.param(any_p(predicate=always_true_p), 'label="∃"', id="any"),
        pytest.param(Implies(NamedPredicate(name="p"), NamedPredicate(name="q")), 'label="=>"', id="implies"),
        pytest.param(~always_true_p, 'label="¬"', id="not"),
        pytest.param(eq_p(13), 'label="x = 13"', id="eq"),
        pytest.param(ge_p(13), 'label="x ≥ 13"', id="ge"),
        pytest.param(gt_p(13), 'label="x > 13"', id="gt"),
        pytest.param(le_p(13), 'label="x ≤ 13"', id="le"),
        pytest.param(lt_p(13), 'label="x < 13"', id="lt"),
        pytest.param(ne_p(13), 'label="x ≠ 13"', id="ne"),
        pytest.param(is_dict_of_p((is_str_p, is_int_p)), "label=is_dict_of", id="dict_of"),
        pytest.param(is_tuple_of_p(is_str_p, is_int_p), "label=is_tuple_of", id="tuple_of"),
        pytest.param(is_none_p, 'label="x = None"', id="is_none"),
        pytest.param(is_not_none_p, 'label="x ≠ None"', id="is_not_none"),
        pytest.param(fn_p(lambda x: x), 'label="fn: <lambda>"', id="fn"),
        pytest.param(comp_p(lambda x: 2 * x, predicate=ge_p(2)), 'label="x ≥ 2"', id="comp"),
        pytest.param(NamedPredicate(name="p"), "label=p", id="named"),
        pytest.param(is_instance_p(str), "label=is_str_p", id="is_instance"),
        pytest.param(is_str_p | (is_list_p & all_p(lazy_p("ref"))), "label=ref", id="lazy"),
        pytest.param(is_str_p | (is_list_p & all_p(root_p)), "label=root", id="root"),
        pytest.param(is_str_p | (is_list_p & all_p(this_p)), "label=this", id="this"),
        pytest.param(tee_p(fn=lambda _: None), "label=tee", id="tee"),
        pytest.param(
            is_str_p | (is_list_p & all_p(lazy_p("unknown_ref"))), "label=unknown_ref", id="lazy_unknown_reference"
        ),
        pytest.param(
            juxt_p(is_int_p, is_str_p, evaluate=exactly_one_p(predicate=eq_p(True))),
            'label="count_p(eq_p(True), eq_p(1))"',
            id="juxt",
        ),
        pytest.param(count_p(is_int_p, eq_p(2)), "label=count", id="count"),
        pytest.param(exactly_n(3, is_int_p), 'label="exactly 3"', id="exactly"),
        pytest.param(has_key_p(eq_p("name")), "label=has_key", id="has_key"),
        pytest.param(keys_p(eq_p("a")), "label=keys", id="keys"),
        pytest.param(values_p(eq_p("a")), "label=values", id="values"),
        pytest.param(items_p(eq_p("a")), "label=items", id="items"),
        pytest.param(has_length_p(eq_p(3)), "label=has_length", id="has_length"),
        pytest.param(has_path_p(eq_p("a"), eq_p("b")), 'label="x = b"', id="has_path"),
        pytest.param(is_close_p(1.0), 'label="x ≈ 1.0', id="is_close"),
        pytest.param(is_same_p(always_true_p), "label=is_same", id="is_same"),
        pytest.param(is_subclass_p(int), 'label="subclass of int"', id="subclass_single"),
        pytest.param(is_subclass_p((int, str)), 'label="subclass of int, str"', id="subclass_tuple"),
        pytest.param(is_subclass_p(int | str), 'label="subclass of int, str"', id="subclass_union"),
        pytest.param(is_list_of_p(is_int_p), "label=is_list_of", id="list_of"),
        pytest.param(match_p(is_int_p, is_str_p), "label=match", id="match"),
        pytest.param(optional(is_int_p), 'label="?"', id="optional"),
        pytest.param(plus(is_int_p), 'label="+"', id="plus"),
        pytest.param(reduce_p(lambda acc, x: (acc + x, ge_p(0)), 0), 'label="reduce(<lambda>, 0)"', id="reduce"),
        pytest.param(regex_p(r"\d+"), r'label="~/\d+/"', id="regex"),
        pytest.param(repeat(2, 4, is_int_p), 'label="{2,4}"', id="repeat"),
        pytest.param(is_set_of_p(is_int_p), "label=is_set_of", id="set_of"),
        pytest.param(is_frozendict_of_p((is_str_p, is_int_p)), "label=is_frozendict_of", id="frozendict_of"),
        pytest.param(is_frozenset_of_p(is_int_p), "label=is_frozenset_of", id="frozenset_of"),
        pytest.param(star(is_int_p), 'label="*"', id="star"),
    ],
)
def test_format_dot_node_label(predicate, label):
    assert label in to_dot(predicate).source


def test_format_dot_show_optimized_adds_the_optimized_predicate():
    predicate = always_true_p & always_false_p

    dot = to_dot(predicate, show_optimized=True)

    assert 'label="Optimized predicate"' in dot.source


def test_format_dot_unknown(unknown_p):
    with pytest.raises(ValueError, match="unknown"):
        to_dot(unknown_p)


def test_format_dot_unknown_nested_is_an_error(unknown_p):
    result = render(to_dot(always_true_p), always_true_p & ~unknown_p, iter(range(100)))

    assert isinstance(result, Error)


@pytest.mark.parametrize(
    ["predicate", "label"],
    [
        (ge_le_p(13, 42), "13 ≤ x ≤ 42"),
        (ge_lt_p(13, 42), "13 ≤ x < 42"),
        (gt_le_p(13, 42), "13 < x ≤ 42"),
        (gt_lt_p(13, 42), "13 < x < 42"),
        (in_p({1}), "x ∈ {1}"),
        (not_in_p({1}), "x ∉ {1}"),
    ],
)
def test_format_dot_labels(predicate, label):
    assert f'label="{label}"' in to_dot(predicate).source


def test_format_dot_not_in_has_its_own_node_name():
    assert "not_in_0" in to_dot(not_in_p({1})).source
