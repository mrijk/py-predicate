import pytest
from more_itertools import consume, take

from generator.generate_false.helpers import assert_generated_false
from predicate import (
    always_false_p,
    always_true_p,
    eq_p,
    exercise,
    fn_p,
    ge_p,
    generate_false,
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
    is_none_p,
    is_set_of_p,
    is_str_p,
    is_tuple_of_p,
    lt_p,
    ne_p,
)
from predicate.count_predicate import count_p
from predicate.generator.generate_false import generate_has_path
from predicate.generator.helpers import random_ints
from predicate.has_path_predicate import HasPathPredicate
from predicate.struct_predicate import StructPredicate


@pytest.mark.parametrize(
    "key_value_predicates",
    [
        ([(is_str_p, is_int_p), (is_str_p, is_int_p)]),
        ([(is_str_p, is_int_p), (is_str_p, is_bool_p)]),
    ],
)
def test_dict_of(key_value_predicates):
    predicate = is_dict_of_p(*key_value_predicates)

    assert_generated_false(predicate)


def test_dict_of_without_key_value_predicates():
    # nothing satisfies it, so any dict is false
    assert_generated_false(is_dict_of_p())
    assert_generated_false(is_frozendict_of_p())


def test_frozendict_of():
    predicate = is_frozendict_of_p((is_str_p, is_int_p))

    assert_generated_false(predicate)


@pytest.mark.parametrize(
    "iterable_of_p",
    [
        is_int_p,
    ],
)
def test_iterable_of(iterable_of_p):
    predicate = is_iterable_of_p(iterable_of_p)

    assert_generated_false(predicate)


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

    assert_generated_false(predicate)


@pytest.mark.parametrize(
    "tuple_types_p",
    [
        (),
        (is_bool_p,),
        (is_int_p,),
        (is_str_p,),
        (is_int_p, is_int_p),
        (is_int_p, is_str_p, is_float_p),
    ],
)
def test_tuple_of(tuple_types_p):
    predicate = is_tuple_of_p(*tuple_types_p)

    assert_generated_false(predicate)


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

    assert_generated_false(predicate)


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

    assert_generated_false(predicate)


def test_generate_false_has_length_when_every_length_is_valid():
    assert take(3, generate_false(has_length_p(ge_p(0)))) == []


def test_set_of_false_ends_when_no_element_can_be_false():
    # always_true_p has no false values, so no set has an element failing it: the stream ends instead of hanging
    assert list(generate_false(is_set_of_p(always_true_p))) == []
    assert list(generate_false(is_frozenset_of_p(always_true_p))) == []
    assert list(generate_false(is_frozenset_of_p(ge_p(0) | lt_p(0)))) == []


@pytest.mark.parametrize(
    "length_p",
    [
        # the optimizer can't tell that no length is both in (1, 2) and above 5
        pytest.param(
            in_p([1, 2]) & fn_p(lambda x: x > 5, generate_true_fn=lambda: random_ints(lower=6)), id="never_true"
        ),
        pytest.param(is_none_p, id="not_an_int"),
    ],
)
def test_set_of_false_with_a_length_that_is_never_true_or_not_an_int(length_p):
    values = take(5, generate_false(is_set_of_p(ge_p(0)), length_p=length_p))

    assert values
    assert all(not is_set_of_p(ge_p(0))(value) for value in values)  # invariant over generated samples


def test_struct_false_ends_extra_key_values_when_a_required_field_is_never_true():
    predicate = StructPredicate(required={"a": always_false_p}, optional={})
    # no dict has a valid "a" to be extended with an extra key: those dicts end instead of raising (PEP 479)
    values = take(10, generate_false(predicate))
    assert values
    assert all(not predicate(value) for value in values)


@pytest.mark.parametrize("path", [[always_true_p], [eq_p("a"), always_true_p]])
def test_has_path_false_ends_when_a_part_has_no_false_values(path):
    # nothing is false for always_true_p: the stream ends instead of raising (PEP 479)
    predicate = HasPathPredicate(path=path)

    values = list(generate_false(predicate))

    assert values
    assert all(not predicate(value) for value in values)  # invariant over generated samples


@pytest.mark.parametrize("attempt", range(5))  # repeated: one draw of generated paths could be lucky
def test_generate_has_path_is_exercisable(attempt):
    # the path is annotated as non-empty: an empty path can't be called, let alone generated for
    consume(exercise(generate_has_path, None, 20))


def test_generate_count_without_invalid_count_ends():
    # every count that is not ge_p(0) is negative: there is no invalid count, and searching for one must not hang
    assert list(generate_false(count_p(ne_p(0), ge_p(0)))) == []
