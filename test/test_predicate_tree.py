import dataclasses

import predicate
from predicate import (
    all_p,
    always_true_p,
    count_p,
    eq_p,
    ge_p,
    is_dict_of_p,
    is_list_of_p,
    is_str_p,
    is_struct_p,
    is_tuple_of_p,
    juxt_p,
    le_p,
    recur_p,
    this_p,
)
from predicate.predicate import Predicate
from predicate.predicate_tree import walk


def all_predicate_classes(klass=Predicate):
    for subclass in klass.__subclasses__():
        yield subclass
        yield from all_predicate_classes(subclass)


def test_leaf_has_no_children():
    assert list(ge_p(1).children) == []


def test_walk_leaf():
    assert list(walk(ge_p(1))) == [ge_p(1)]


def test_walk_is_pre_order():
    p = ge_p(1) & ~le_p(5)

    assert list(walk(p)) == [p, ge_p(1), ~le_p(5), le_p(5)]


def test_children_of_all_p():
    assert list(all_p(ge_p(1)).children) == [ge_p(1)]


def test_children_of_dict_of_p():
    p = is_dict_of_p((eq_p("a"), eq_p(1)), (eq_p("b"), eq_p(2)))

    assert list(p.children) == [eq_p("a"), eq_p(1), eq_p("b"), eq_p(2)]


def test_children_of_struct_p():
    p = is_struct_p(required={"a": eq_p(1)}, optional={"b": eq_p(2)})

    assert list(p.children) == [eq_p(1), eq_p(2)]


def test_children_of_tuple_of_p():
    assert list(is_tuple_of_p(eq_p(1), eq_p(2)).children) == [eq_p(1), eq_p(2)]


def test_children_of_juxt_p():
    p = juxt_p(ge_p(1), le_p(5), evaluate=all_p(always_true_p))

    assert list(p.children) == [ge_p(1), le_p(5), all_p(always_true_p)]


def test_walk_recursive_predicate_terminates():
    p = is_str_p | is_list_of_p(this_p)

    assert [repr(node) for node in walk(p)] == [repr(p), "is_str_p", repr(is_list_of_p(this_p)), "this_p"]


def test_walk_recur_p_visits_first_predicate_only():
    p = recur_p(lambda a: ge_p(a), predicate_1=ge_p(1))

    assert list(walk(p)) == [p, ge_p(1)]


def test_every_predicate_with_predicate_fields_has_children():
    """A compound predicate that forgets to override children would be seen as a leaf."""

    def has_predicate_field(klass):
        return any(
            "Predicate[" in str(field.type) and "Callable" not in str(field.type) for field in dataclasses.fields(klass)
        )

    compound = [
        klass
        for klass in all_predicate_classes()
        if klass.__module__.startswith(predicate.__name__ + ".")
        and dataclasses.is_dataclass(klass)
        and has_predicate_field(klass)
    ]

    assert compound
    assert [klass for klass in compound if klass.children is Predicate.children] == []


def test_contains_looks_through_all_nested_predicates():
    p = is_list_of_p(~(ge_p(1) & le_p(5)))

    assert all(node in p for node in walk(p))
    assert eq_p(1) not in p


def test_contains_looks_into_predicates_without_a_dedicated_override():
    p = count_p(ge_p(1), eq_p(2))

    assert ge_p(1) in p
    assert eq_p(2) in p
    assert ge_p(2) not in p


def test_contains_recursive_predicate():
    p = is_str_p | is_list_of_p(this_p)

    assert is_str_p in p
    assert eq_p(1) not in p
