from collections import Counter
from itertools import chain, repeat

import pytest
from more_itertools import first, take

from predicate import (
    all_p,
    always_true_p,
    eq_p,
    fn_p,
    ge_le_p,
    ge_p,
    has_length_p,
    in_p,
    is_bool_p,
    is_container_p,
    is_dict_p,
    is_frozenset_p,
    is_hashable_p,
    is_int_p,
    is_list_p,
    is_set_p,
    is_str_p,
    is_tuple_p,
    le_p,
)
from predicate.generator.helpers import (
    random_containers,
    random_counters_around,
    random_dicts,
    random_first_from_iterables,
    random_frozensets,
    random_hashables,
    random_ints,
    random_iterables,
    random_lengths,
    random_lists,
    random_sets,
    random_tuples,
    sample_optional_fields,
)


def test_random_containers():
    containers = take(10, random_containers())

    all_container = all_p(is_container_p)

    assert all_container(containers)


def test_random_dicts():
    dicts = take(10, random_dicts())

    all_dict = all_p(is_dict_p)

    assert first(dicts) == {}
    assert all_dict(dicts)


def test_random_dicts_with_value_p():
    value_p = in_p({"foo", "bar", "foobar"})
    dicts = take(10, random_dicts(value_p=value_p))

    all_dict = all_p(is_dict_p)

    assert first(dicts) == {}
    assert all_dict(dicts)


def test_random_hashables():
    hashables = take(10, random_hashables())

    all_hashable = all_p(is_hashable_p)

    assert all_hashable(hashables)


def test_random_list():
    lists = take(10, random_lists())

    all_lists = all_p(is_list_p)

    assert first(lists) == []
    assert all_lists(lists)


def test_random_list_with_limits():
    length_p = ge_le_p(lower=3, upper=5)
    lists = take(10, random_lists(length_p=length_p))

    all_lists = all_p(is_list_p & has_length_p(length_p))

    assert all_lists(lists)


@pytest.mark.parametrize("value_p", [is_int_p])
def test_random_list_with_value_p(value_p):
    lists = take(10, random_lists(value_p=value_p))

    all_lists = all_p(is_list_p & all_p(value_p))

    assert all_lists(lists)


def test_random_sets():
    sets = take(10, random_sets())

    all_sets = all_p(is_set_p)

    assert first(sets) == set()
    assert all_sets(sets)


def test_random_frozensets():
    sets = take(10, random_frozensets())

    all_frozensets = all_p(is_frozenset_p)

    assert first(sets) == frozenset()
    assert all_frozensets(sets)


def test_random_sets_that_cannot_be_that_large_end():
    # there are only 2 bools: a set of 3 or more can't exist, and searching for one must not hang
    assert list(random_sets(length_p=ge_p(3), value_p=is_bool_p)) == []
    assert list(random_frozensets(length_p=ge_p(3), value_p=is_bool_p)) == []


def test_random_sets_with_limits():
    length_p = ge_le_p(lower=3, upper=5)
    sets = take(10, random_sets(length_p=length_p))

    all_sets = all_p(is_set_p & has_length_p(length_p=length_p))

    assert all_sets(sets)


@pytest.mark.parametrize("value_p", [ge_p(2)])
def test_random_sets_with_value_p(value_p):
    sets = take(10, random_sets(value_p=value_p))

    all_sets = all_p(is_set_p & all_p(value_p))

    assert all_sets(sets)


def test_random_tuples():
    tuples = take(10, random_tuples())

    all_tuples = all_p(is_tuple_p)

    assert first(tuples) == ()
    assert all_tuples(tuples)


def test_random_tuples_with_limits():
    length_p = ge_le_p(lower=3, upper=5)

    tuples = take(10, random_tuples(length_p=length_p))

    all_tuples = all_p(is_tuple_p & has_length_p(length_p=length_p))

    assert all_tuples(tuples)


@pytest.mark.parametrize("value_p", [ge_p(2)])
def test_random_tuples_with_value_p(value_p):
    tuples = take(10, random_tuples(value_p=value_p))

    all_tuples = all_p(is_tuple_p & all_p(value_p))

    assert all_tuples(tuples)


def test_random_dicts_with_few_distinct_keys():
    # Only one key exists, so the dicts hold at most that key, instead of waiting for more forever
    dicts = take(20, random_dicts(key_p=eq_p(3)))

    assert dicts
    assert all(set(d) <= {3} for d in dicts)


def test_random_lengths_empty_once_and_first():
    # #356: exercise with a small n only sees the start of the stream
    lengths = take(50, random_lengths(ge_le_p(lower=0, upper=10)))

    assert lengths[0] == 0
    assert all(0 < length <= 10 for length in lengths[1:])


def test_random_lengths_without_zero():
    values = take(20, random_lengths(ge_le_p(lower=3, upper=5)))

    assert values
    assert all(length >= 3 for length in values)


def test_random_lengths_only_zero():
    assert take(5, random_lengths(eq_p(0))) == [0, 0, 0, 0, 0]


def test_random_lengths_ignores_non_ints():
    values = take(50, random_lengths(always_true_p))

    assert values
    assert all(isinstance(length, int) for length in values)


def test_random_lengths_ignores_bools():
    assert not any(isinstance(length, bool) for length in take(50, random_lengths(always_true_p)))


def test_random_lengths_without_ints():
    assert list(random_lengths(is_str_p)) == []


@pytest.mark.parametrize("generator", [random_lists, random_sets, random_tuples, random_dicts, random_iterables])
def test_random_collections_empty_once_and_first(generator):
    values = take(20, generator())

    assert len(values[0]) == 0
    assert all(values[1:])


def test_random_iterables_doesnt_run_out():
    # Used to yield [], {}, (), "" and stop whenever length 0 was allowed
    assert len(take(20, random_iterables())) == 20


def test_random_first_from_iterables_drops_exhausted():
    values = take(10, random_first_from_iterables(iter([1, 2]), iter([3])))

    assert sorted(values) == [1, 2, 3]


def test_sample_optional_fields():
    generators = {"a": iter([1]), "b": iter([]), "c": iter(["x", "y"])}

    samples = [sample_optional_fields(generators) for _ in range(20)]

    assert all(set(sample) <= {"a", "c"} for sample in samples)  # b has no value to give
    assert sample_optional_fields({}) == {}


def test_random_lengths_without_a_valid_length():
    # a collection has no negative length: nothing is usable, and looking through the negative numbers never ends
    assert take(3, random_lengths(~ge_p(0))) == []


def test_random_lengths_for_a_length_that_is_never_true():
    # the optimizer can't tell that no length is both in (1, 2) and above 5
    never = in_p([1, 2]) & fn_p(lambda x: x > 5, generate_true_fn=lambda: random_ints(lower=6))
    assert list(random_lengths(never)) == []


def test_random_lengths_that_only_allow_zero_end(monkeypatch):
    # a rare 0 in the first draws must not make the search for the next 0 run forever
    monkeypatch.setattr("predicate.generate_true", lambda predicate: chain([0], repeat(-1)))

    assert list(random_lengths(le_p(0))) == [0, 0]


@pytest.mark.parametrize("v", [Counter(), Counter(a=2), Counter(a=-1), Counter(a=-3, b=2)])
def test_random_counters_around_handles_any_counts(v):
    counters = take(50, random_counters_around(v))

    assert len(counters) == 50
    assert all(count > 0 for counter in counters for count in counter.values())
