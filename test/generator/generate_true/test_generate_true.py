import sys
import uuid
from datetime import datetime, timedelta

import pytest
from more_itertools import consume, take

from generator.generate_true.helpers import assert_generated_true
from generator.helpers import combinations_of_2
from predicate import (
    all_p,
    always_false_p,
    always_true_p,
    any_p,
    comp_p,
    eq_false_p,
    eq_p,
    eq_true_p,
    exercise,
    fn_p,
    ge_le_p,
    ge_lt_p,
    ge_p,
    generate_true,
    gt_le_p,
    gt_lt_p,
    gt_p,
    has_key_p,
    in_p,
    is_bool_p,
    is_callable_p,
    is_complex_p,
    is_container_p,
    is_datetime_p,
    is_dict_p,
    is_empty_p,
    is_even_p,
    is_falsy_p,
    is_float_p,
    is_frozendict_p,
    is_frozenset_p,
    is_hashable_p,
    is_inf_p,
    is_int_p,
    is_iterable_p,
    is_list_p,
    is_module_p,
    is_nan_p,
    is_none_p,
    is_normal_p,
    is_not_empty_p,
    is_not_none_p,
    is_number_p,
    is_odd_p,
    is_p,
    is_predicate_of_p,
    is_predicate_p,
    is_regex_p,
    is_sentinel_p,
    is_set_p,
    is_str_p,
    is_struct_p,
    is_subnormal_p,
    is_template_p,
    is_truthy_p,
    is_tuple_of_p,
    is_tuple_p,
    is_uuid_p,
    le_p,
    lt_p,
    ne_p,
    neg_p,
    not_in_p,
    pos_p,
    recur_p,
    regex_p,
    tee_p,
    zero_p,
)
from predicate.generator.generate_true import generate_predicate_of
from predicate.generator.helpers import random_ints
from predicate.set_predicates import intersects_p, is_real_subset_p, is_real_superset_p, is_subset_p, is_superset_p


def foo(self) -> bool:
    return True


@pytest.mark.parametrize(
    "predicate",
    [
        any_p(is_uuid_p),
        any_p(is_tuple_of_p(is_uuid_p, in_p({"foo", "bar"}), is_truthy_p)),
        eq_false_p,
        eq_true_p,
        has_key_p(eq_p("foo")),
        is_bool_p,
        is_callable_p,
        is_complex_p,
        is_container_p,
        is_datetime_p,
        is_dict_p,
        is_falsy_p,
        is_empty_p,
        is_even_p,
        is_float_p,
        is_hashable_p,
        is_inf_p,
        is_iterable_p,
        is_list_p,
        is_nan_p,
        is_none_p,
        is_number_p,
        is_not_empty_p,
        is_not_none_p,
        is_odd_p,
        is_regex_p,
        is_truthy_p,
        is_int_p,
        is_predicate_p,
        is_frozenset_p,
        is_set_p,
        is_str_p,
        is_tuple_p,
        ~is_int_p,
        is_int_p ^ is_str_p,
        is_uuid_p,
        ne_p(2),
        not_in_p([2, "foo", uuid.uuid4()]),
        # Nothing is in an empty set: not_in_p(set()) generated no values, so any_p(...) got empty iterables
        not_in_p(set()),
        any_p(not_in_p(set())),
        is_struct_p(optional={"x": not_in_p(set())}),
        regex_p("^foo"),
        neg_p,
        pos_p,
        # property_p(cast(Callable, property(fget=foo))),
        zero_p,
        intersects_p({1, 2, 3}),
        is_real_subset_p({1, 2, 3}),
        is_real_superset_p({1, 2, 3}),
        is_subset_p({1, 2, 3}),
        is_superset_p({1, 2, 3}),
    ],
)
def test_generate_true(predicate):
    assert_generated_true(predicate)


@pytest.mark.parametrize(
    "predicate",
    [
        is_module_p,
        is_normal_p,
        is_subnormal_p,
        pytest.param(
            is_template_p, marks=pytest.mark.skipif(sys.version_info < (3, 14), reason="requires Python 3.14+")
        ),
        pytest.param(
            is_frozendict_p, marks=pytest.mark.skipif(sys.version_info < (3, 15), reason="requires Python 3.15+")
        ),
        pytest.param(
            is_sentinel_p, marks=pytest.mark.skipif(sys.version_info < (3, 15), reason="requires Python 3.15+")
        ),
    ],
)
def test_generate_true_new_python_types(predicate):
    assert_generated_true(predicate)


@pytest.mark.parametrize("predicate_pair", combinations_of_2())
def test_generate_true_or(predicate_pair):
    predicate_1, predicate_2 = predicate_pair
    predicate = predicate_1 | predicate_2
    assert_generated_true(predicate)


def test_generate_tee():
    predicate = tee_p(fn=lambda x: x) & eq_p(2)

    assert_generated_true(predicate)


@pytest.mark.parametrize("all_predicate", [ge_p(2), is_str_p, is_list_p])
def test_generate_all(all_predicate):
    predicate = all_p(all_predicate)

    assert_generated_true(predicate)


@pytest.mark.parametrize("value", [2, "foo", "3.14", "complex(1, 2)"])
def test_generate_eq(value):
    predicate = eq_p(value)

    assert_generated_true(predicate)


@pytest.mark.parametrize("value", [True])
def test_generate_is(value):
    predicate = is_p(value)

    assert_generated_true(predicate)


@pytest.mark.parametrize(
    "value",
    [
        2,
        "foo",
        3.14,
        datetime.now(),
        uuid.uuid4(),
    ],
)
def test_generate_ge(value):
    predicate = ge_p(value)

    assert_generated_true(predicate)


@pytest.mark.parametrize(
    "value",
    [
        2,
        "foo",
        3.14,
        datetime.now(),
        uuid.uuid4(),
    ],
)
def test_generate_gt(value):
    predicate = gt_p(value)

    assert_generated_true(predicate)


@pytest.mark.parametrize(
    "value",
    [
        2,
        "foo",
        3.14,
        datetime.now(),
        uuid.uuid4(),
    ],
)
def test_generate_le(value):
    predicate = le_p(value)

    assert_generated_true(predicate)


@pytest.mark.parametrize(
    "value",
    [
        2,
        "foo",
        3.14,
        datetime.now(),
        uuid.uuid4(),
    ],
)
def test_generate_lt(value):
    predicate = lt_p(value)

    assert_generated_true(predicate)


@pytest.mark.parametrize(
    "lower, upper",
    [
        (2, 5),
        # ("bar", "foo"),
        (3.14, 42.1),
        (datetime.now(), datetime.now() + timedelta(days=1)),
        # uuid.uuid4(),
    ],
)
def test_generate_ge_le(lower, upper):
    predicate = ge_le_p(lower, upper)

    assert_generated_true(predicate)


@pytest.mark.parametrize(
    "lower, upper",
    [
        (2, 5),
        # ("bar", "foo"),
        (3.14, 42.1),
        (datetime.now(), datetime.now() + timedelta(days=1)),
        # uuid.uuid4(),
    ],
)
def test_generate_ge_lt(lower, upper):
    predicate = ge_lt_p(lower, upper)

    assert_generated_true(predicate)


@pytest.mark.parametrize(
    "lower, upper",
    [
        (2, 5),
        # ("bar", "foo"),
        (3.14, 42.1),
        (datetime.now(), datetime.now() + timedelta(days=1)),
        # uuid.uuid4(),
    ],
)
def test_generate_gt_le(lower, upper):
    predicate = gt_le_p(lower, upper)

    assert_generated_true(predicate)


@pytest.mark.parametrize(
    "lower, upper",
    [
        (2, 5),
        # ("bar", "foo"),
        (3.14, 42.1),
        (datetime.now(), datetime.now() + timedelta(days=1)),
        # uuid.uuid4(),
    ],
)
def test_generate_gt_lt(lower, upper):
    predicate = gt_lt_p(lower, upper)

    assert_generated_true(predicate)


@pytest.mark.parametrize(
    "predicate",
    [
        ge_lt_p(0, 0),
        gt_le_p(0, 0),
        gt_lt_p(0, 0),
        gt_lt_p(0, 1),
        ge_le_p(1, 0),
        ge_lt_p(0.0, 0.0),
        gt_lt_p(0.0, 0.0),
        ge_le_p(1.0, 0.0),
        ge_lt_p(datetime(2024, 1, 1), datetime(2024, 1, 1)),
        gt_lt_p(datetime(2024, 1, 1), datetime(2024, 1, 1)),
        any_p(ge_lt_p(0, 0)),
        any_p(always_false_p),
    ],
)
def test_generate_true_empty_range(predicate):
    # No value fits: the generator yields nothing, instead of looping forever (ints, floats) or raising (datetimes)
    assert take(5, generate_true(predicate)) == []


def test_generate_true_single_value_datetime_range():
    assert take(3, generate_true(ge_le_p(datetime(2024, 1, 1), datetime(2024, 1, 1)))) == [datetime(2024, 1, 1)] * 3


@pytest.mark.parametrize("predicate", [all_p(ge_lt_p(0, 0)), all_p(always_false_p)])
def test_generate_true_all_of_nothing(predicate):
    # Only an empty collection has no items to fail the predicate
    assert take(5, generate_true(predicate)) == [[]] * 5


@pytest.mark.parametrize("klass", [bool, float, int, str])
def test_predicate_of(klass):
    predicate = is_predicate_of_p(klass)

    assert_generated_true(predicate)


def test_generate_always_false_p():
    predicate = always_false_p

    assert not list(generate_true(predicate))


def test_generate_xor_always_false():
    predicate = always_true_p ^ always_true_p

    assert not list(generate_true(predicate))


def test_generate_xor_with_a_side_that_has_no_value():
    # x < 0 xor x >= 0 is always true, but the optimizer doesn't see it: for ge_p(0) ^ that, one side has no value at all
    always_true = lt_p(0) ^ ~(ne_p(0) ^ gt_p(0))

    values = take(8, generate_true(ge_p(0) ^ always_true))

    assert len(values) == 8
    assert all(value < 0 for value in values)


def test_generate_always_true_p():
    predicate = always_true_p

    assert_generated_true(predicate)


def test_generate_fn_p():
    def generate_true_fn():
        yield from [1, 3]

    predicate = fn_p(lambda x: x % 2, generate_true_fn=generate_true_fn)

    assert_generated_true(predicate)


def test_generate_fn_with_missing_generate():
    predicate = fn_p(lambda x: x % 2)

    with pytest.raises(ValueError, match="Please register generator type"):
        take(5, generate_true(predicate))


def test_generate_true_unknown(unknown_p):
    with pytest.raises(ValueError, match="Please register generator for correct predicate type"):
        take(5, generate_true(unknown_p))


@pytest.mark.parametrize(
    "compare_predicate",
    [
        ge_p,
        gt_p,
        le_p,
        lt_p,
    ],
)
def test_generate_true_unknown_compare(compare_predicate):
    predicate = compare_predicate(v=None)
    with pytest.raises(ValueError, match="Can't generate for type <class 'NoneType'>"):
        take(5, generate_true(predicate))


@pytest.mark.parametrize(
    "range_predicate",
    [
        ge_le_p,
        ge_lt_p,
        gt_le_p,
        gt_lt_p,
    ],
)
def test_generate_true_unknown_range(range_predicate):
    predicate = range_predicate(lower="bar", upper="foo")
    with pytest.raises(ValueError, match="Can't generate for type <class 'str'>"):
        take(5, generate_true(predicate))


def test_generate_true_and_where_one_side_rarely_matches():
    # Random tuples are only rarely empty: generate_and used to wait forever for the next one
    assert take(10, generate_true(is_tuple_p & is_empty_p)) == [()] * 10


def test_generate_true_ignores_unknown_kwargs():
    values = take(5, generate_true(is_str_p, length_p=ge_p(1)))

    assert values
    assert all(isinstance(value, str) for value in values)
    assert take(3, generate_true(eq_p(2), length_p=ge_p(1))) == [2, 2, 2]


def test_recur_with_a_start_that_is_never_true():
    never = in_p([1, 2]) & fn_p(lambda x: x > 5, generate_true_fn=lambda: random_ints(lower=6))
    assert list(generate_true(recur_p(lambda x: eq_p(x), empty=False, predicate_1=never))) == []


def test_comp_true_ends_when_no_value_is_true():
    assert list(generate_true(comp_p(lambda x: 0, eq_p(1)))) == []


@pytest.mark.parametrize("attempt", range(5))  # repeated: one draw of generated classes could be lucky
def test_generate_predicate_of_is_exercisable(attempt):
    # the class is annotated with the ones predicates can be generated for, not an arbitrary class like bytearray
    consume(exercise(generate_predicate_of, None, 30))


def test_generate_recur_not_empty_with_only_empty_lengths_ends():
    # a non-empty recur can't have length 0, and searching for another length must not hang
    predicate = recur_p(lambda x: eq_p(0), empty=False, predicate_1=eq_p(0))

    assert list(generate_true(predicate, length_p=eq_p(0))) == []
