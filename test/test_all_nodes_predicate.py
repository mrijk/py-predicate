import pytest

from predicate import all_nodes_p, always_true_p, ge_p, le_p
from predicate.ge_predicate import GePredicate
from predicate.is_instance_predicate import is_instance_p
from predicate.not_predicate import NotPredicate

no_not_p = ~is_instance_p(NotPredicate)


@pytest.mark.parametrize(
    ("p", "expected"),
    [
        (ge_p(1), True),
        (ge_p(1) & le_p(5), True),
        (ge_p(1) | ge_p(2) | le_p(5), True),
        (~ge_p(1), False),
        (ge_p(1) & ~le_p(5), False),
        (3, False),
    ],
)
def test_all_nodes(p, expected):
    assert all_nodes_p(no_not_p)(p) is expected


def test_all_nodes_of_type():
    assert all_nodes_p(is_instance_p(GePredicate))(ge_p(1))
    assert not all_nodes_p(is_instance_p(GePredicate))(ge_p(1) & ge_p(2))


def test_all_nodes_repr():
    assert repr(all_nodes_p(always_true_p)) == "all_nodes_p(always_true_p)"


def test_all_nodes_children():
    assert list(all_nodes_p(always_true_p).children) == [always_true_p]


def test_all_nodes_explain():
    explanation = all_nodes_p(no_not_p).explain(ge_p(1) & ~le_p(5))

    assert explanation["result"] is False
    assert "~le_p(5)" in explanation["reason"]


def test_all_nodes_explain_not_a_predicate():
    assert "not a predicate" in all_nodes_p(no_not_p).explain(3)["reason"]
