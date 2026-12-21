import sys

import pytest
from more_itertools import consume, take

from generator.generate_true.helpers import assert_generated_true
from predicate import (
    all_p,
    always_false_p,
    always_true_p,
    count_p,
    eq_p,
    exercise,
    fn_p,
    ge_le_p,
    ge_p,
    generate_true,
    gt_p,
    has_length_p,
    in_p,
    is_bool_p,
    is_datetime_p,
    is_dict_of_p,
    is_float_p,
    is_frozendict_of_p,
    is_frozenset_of_p,
    is_int_p,
    is_iterable_of_p,
    is_list_of_p,
    is_predicate_p,
    is_set_of_p,
    is_str_p,
    is_truthy_p,
    is_tuple_of_p,
    is_uuid_p,
    lt_p,
)
from predicate.generator.generate_true import generate_has_path
from predicate.generator.helpers import random_ints
from predicate.has_path_predicate import HasPathPredicate


@pytest.mark.parametrize(
    "key_value_predicates",
    [
        ([(is_str_p, is_int_p)]),
    ],
)
def test_dict_of(key_value_predicates):
    predicate = is_dict_of_p(*key_value_predicates)

    assert_generated_true(predicate)


@pytest.mark.skipif(sys.version_info < (3, 15), reason="frozendict requires Python 3.15+")
def test_frozendict_of():
    predicate = is_frozendict_of_p((is_str_p, is_int_p))

    assert_generated_true(predicate)


@pytest.mark.parametrize(
    "iterable_of_p",
    [
        is_int_p,
    ],
)
def test_iterable_of(iterable_of_p):
    predicate = is_iterable_of_p(iterable_of_p)

    assert_generated_true(predicate)


@pytest.mark.parametrize(
    "list_type_p",
    [
        is_bool_p,
        is_datetime_p,
        is_float_p,
        is_int_p,
        is_str_p,
        is_int_p | is_str_p,
        is_bool_p | is_datetime_p | is_str_p,
    ],
)
def test_list_of(list_type_p):
    predicate = is_list_of_p(list_type_p)

    assert_generated_true(predicate)


@pytest.mark.parametrize(
    "tuple_types_p",
    [
        (is_bool_p,),
        (is_int_p,),
        (is_str_p,),
        (is_int_p, is_int_p),
        (is_uuid_p, in_p({"foo", "bar"}), is_truthy_p),
    ],
)
def test_tuple_of(tuple_types_p):
    predicate = is_tuple_of_p(*tuple_types_p)

    assert_generated_true(predicate)


@pytest.mark.parametrize(
    "set_type_p",
    [
        is_bool_p,
        is_datetime_p,
        is_float_p,
        is_int_p,
        is_str_p,
        is_int_p | is_str_p,
        is_bool_p | is_datetime_p | is_str_p,
    ],
)
def test_set_of(set_type_p):
    predicate = is_set_of_p(set_type_p)

    assert_generated_true(predicate)


@pytest.mark.parametrize(
    "set_type_p",
    [
        is_bool_p,
        is_datetime_p,
        is_float_p,
        is_int_p,
        is_str_p,
        is_int_p | is_str_p,
        is_bool_p | is_datetime_p | is_str_p,
    ],
)
def test_frozenset_of(set_type_p):
    predicate = is_frozenset_of_p(set_type_p)

    assert_generated_true(predicate)


@pytest.mark.parametrize(
    "predicate",
    [is_list_of_p(is_int_p), is_set_of_p(is_int_p), all_p(is_int_p)],
)
def test_generate_true_collections_empty_once_and_first(predicate):
    # #356: one empty value, first, so exercise with a small n still sees non-empty values
    values = take(20, generate_true(predicate))

    assert len(values[0]) == 0
    assert all(values[1:])


def test_generate_true_all_of_tuples_with_unhashable_items():
    # A tuple of predicates is Hashable by type, but hashing it fails
    values = take(20, generate_true(all_p(is_tuple_of_p(is_predicate_p, is_predicate_p))))
    assert len(values) == 20


@pytest.mark.parametrize(
    "length_p",
    [
        eq_p(2),
        ge_le_p(lower=1, upper=3),
    ],
)
def test_generate_has_length_p(length_p):
    predicate = has_length_p(length_p=length_p)

    assert_generated_true(predicate)


@pytest.mark.parametrize(
    "length_p, value_p",
    [
        (eq_p(2), is_int_p),
        (ge_le_p(lower=1, upper=3), is_str_p),
    ],
)
def test_generate_has_length_p_with_klass(length_p, value_p):
    predicate = has_length_p(length_p=length_p)
    values_p = all_p(value_p)

    values = take(5, generate_true(predicate, value_p=value_p))
    assert values

    # invariants over generated samples
    assert all(predicate(value) for value in values)
    assert all(values_p(value) for value in values)


def test_count_with_negative_counts_allowed():
    # ge_p(-5) also allows counts below 0, which no iterable has
    values = take(20, generate_true(count_p(eq_p(1), ge_p(-5))))

    assert values
    assert all(count_p(eq_p(1), ge_p(-5))(value) for value in values)


def test_count_without_a_possible_count():
    assert list(generate_true(count_p(eq_p(1), lt_p(0)))) == []


def test_count_with_a_length_that_is_never_true():
    never = in_p([1, 2]) & fn_p(lambda x: x > 5, generate_true_fn=lambda: random_ints(lower=6))
    assert list(generate_true(count_p(eq_p(1), never))) == []


def test_count_of_a_predicate_that_is_never_true():
    # only the count 0 is possible: the stream ends after it instead of coming up short for the larger counts
    predicate = count_p(always_false_p, gt_p(-1))
    values = list(generate_true(predicate))
    assert values
    assert all(predicate(value) for value in values)


@pytest.mark.parametrize("path", [[always_true_p], [is_int_p, is_str_p], [eq_p(True)]])
def test_has_path_true_with_keys_that_are_not_strings(path):
    # a generated key such as True or 0 is a value, not a predicate
    predicate = HasPathPredicate(path=path)

    values = take(5, generate_true(predicate))

    assert values
    assert all(predicate(value) for value in values)  # invariant over generated samples


def test_has_path_true_ends_when_no_value_has_the_path():
    # no key, or no value for the key: the stream ends instead of raising (PEP 479) or searching forever
    assert list(generate_true(HasPathPredicate(path=[always_false_p]))) == []
    assert list(generate_true(HasPathPredicate(path=[eq_p("a"), always_false_p]))) == []


@pytest.mark.parametrize("attempt", range(5))  # repeated: one draw of generated paths could be lucky
def test_generate_has_path_true_is_exercisable(attempt):
    consume(exercise(generate_has_path, None, 20))


def test_generate_set_of_with_more_distinct_values_than_exist_ends():
    # there are only 2 bools: a set of 3 or more can't exist, and searching for one must not hang
    assert list(generate_true(is_set_of_p(is_bool_p), length_p=ge_p(3))) == []
