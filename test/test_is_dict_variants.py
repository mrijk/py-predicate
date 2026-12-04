from collections import Counter, OrderedDict, defaultdict

import pytest
from generator.generate_false.helpers import assert_generated_false
from generator.generate_true.helpers import assert_generated_true

from predicate import is_counter_p, is_defaultdict_p, is_dict_p, is_ordered_dict_p

variants = [is_defaultdict_p, is_ordered_dict_p, is_counter_p]


def test_is_dict_variants():
    assert is_defaultdict_p(defaultdict(int))
    assert is_ordered_dict_p(OrderedDict())
    assert is_counter_p(Counter("aab"))

    # subclasses of dict are dicts, but a plain dict is not one of the subclasses
    assert is_dict_p(defaultdict(int)) and is_dict_p(OrderedDict()) and is_dict_p(Counter())


@pytest.mark.parametrize("predicate", variants)
def test_plain_dict_and_list_are_not_variants(predicate):
    assert not predicate({})
    assert not predicate([])


@pytest.mark.parametrize("predicate", variants)
def test_generate_dict_variants(predicate):
    assert_generated_true(predicate)
    assert_generated_false(predicate)
