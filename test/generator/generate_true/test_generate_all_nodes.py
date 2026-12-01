import pytest

from generator.generate_true.helpers import assert_generated_true
from predicate import all_nodes_p, always_true_p, is_instance_p
from predicate.ge_predicate import GePredicate
from predicate.not_predicate import NotPredicate


@pytest.mark.parametrize("node_p", [always_true_p, ~is_instance_p(NotPredicate), is_instance_p(GePredicate)])
def test_generate_true_all_nodes(node_p):
    assert_generated_true(all_nodes_p(node_p))
