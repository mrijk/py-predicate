import pytest

from generator.generate_false.helpers import assert_generated_false
from predicate import all_nodes_p, is_instance_p
from predicate.ge_predicate import GePredicate
from predicate.not_predicate import NotPredicate


@pytest.mark.parametrize("node_p", [~is_instance_p(NotPredicate), is_instance_p(GePredicate)])
def test_generate_false_all_nodes(node_p):
    assert_generated_false(all_nodes_p(node_p))
