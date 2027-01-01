from typing import Protocol

import pytest

from predicate import (
    all_p,
    always_true_p,
    any_p,
    eq_p,
    explain,
    in_p,
    is_frozenset_of_p,
    is_instance_p,
    is_int_p,
    is_list_of_p,
    is_predicate_of_p,
    is_set_of_p,
)
from predicate.accepts_predicate import accepts_p


@pytest.mark.parametrize(
    "predicate, accepted",
    [
        (eq_p(2), int),
        (eq_p("foo"), str),
        (eq_p(3.14), float),
        (eq_p(2) | eq_p(3), int),
        (eq_p(2) | eq_p("a"), int),
        (eq_p(2) | eq_p("a"), str),
        (eq_p(2) ^ eq_p("a"), int),
        (eq_p(2) ^ eq_p("a"), str),
        (in_p(5), int),
        (in_p(5), str),
        (always_true_p, int),
        (always_true_p, str),
        (is_instance_p(int, str), int),
        (is_instance_p(int, str), str),
        (is_instance_p(str, bool), bool),
    ],
)
def test_accepts(predicate, accepted):
    assert accepts_p(predicate=predicate)(accepted)


@pytest.mark.parametrize(
    "predicate, rejected",
    [
        (eq_p(2), bool),
        (eq_p(2), str),
        (eq_p("foo"), bool),
        (eq_p("foo"), int),
        (eq_p(3.14), str),
        (eq_p(3.14), int),
        (eq_p(3.14), bool),
        (eq_p(2) | eq_p(3), bool),
        (eq_p(2) | eq_p(3), str),
        (eq_p(2) | eq_p(3), float),
        (is_instance_p(int, str), bytes),
        (is_int_p, str),
        (is_int_p, bool),
    ],
)
def test_rejects(predicate, rejected):
    assert not accepts_p(predicate=predicate)(rejected)


def test_accepts_explain():
    accepts = accepts_p(predicate=eq_p(2))

    assert explain(accepts, str) == {"reason": "eq_p(2) does not accept type str", "result": False}


@pytest.mark.parametrize(
    "predicate, container",
    [
        (all_p(is_int_p), tuple),
        (all_p(is_int_p), list[int]),
        (any_p(is_int_p), list),
        (is_list_of_p(is_int_p), list),
        (is_set_of_p(is_int_p), set),
        (is_frozenset_of_p(is_int_p), frozenset),
    ],
)
def test_container_predicate_input_types(predicate, container):
    assert accepts_p(predicate)(container)
    assert not accepts_p(predicate)(int)
    assert is_predicate_of_p(container)(predicate)
    assert not is_predicate_of_p(int)(predicate)


def test_accepts_generic_alias_class_does_not_raise():
    accepts = accepts_p(is_instance_p(list[int]))
    assert accepts(list)
    assert not accepts(int)


def test_is_predicate_of_checks_each_accepted_type():
    predicate = is_instance_p(int, str)
    assert is_predicate_of_p(str)(predicate)
    assert not is_predicate_of_p(bytes)(predicate)


def test_accepts_protocol_among_classes():
    class Closer(Protocol):
        def close(self): ...

    class File:
        def close(self): ...

    accepts = accepts_p(is_instance_p(Closer, int))
    assert accepts(File)
    assert accepts(int)
    assert not accepts(str)


def test_accepts_explain_of_a_non_class():
    assert accepts_p(eq_p(2)).explain_failure(list[int]) == {"reason": "eq_p(2) does not accept type list"}
