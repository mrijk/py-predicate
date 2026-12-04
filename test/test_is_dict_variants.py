from collections import Counter, OrderedDict, defaultdict

from more_itertools import take

from predicate import generate_false, generate_true, is_counter_p, is_defaultdict_p, is_dict_p, is_ordered_dict_p


def test_is_dict_variants():
    assert is_defaultdict_p(defaultdict(int))
    assert is_ordered_dict_p(OrderedDict())
    assert is_counter_p(Counter("aab"))

    for pred in (is_defaultdict_p, is_ordered_dict_p, is_counter_p):
        assert not pred({})
        assert not pred([])
    # subclasses of dict are dicts, but a plain dict is not one of the subclasses
    assert is_dict_p(defaultdict(int)) and is_dict_p(OrderedDict()) and is_dict_p(Counter())


def test_generate_dict_variants():
    for pred in (is_defaultdict_p, is_ordered_dict_p, is_counter_p):
        assert all(pred(v) for v in take(5, generate_true(pred)))
        assert all(not pred(v) for v in take(5, generate_false(pred)))
