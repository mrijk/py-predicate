import sys

import pytest
from hypothesis import given, settings

from predicate import (
    accepts_p,
    all_p,
    always_false_p,
    always_true_p,
    any_p,
    count_p,
    eq_p,
    exactly_one_p,
    fn_p,
    ge_p,
    gt_p,
    implies_p,
    in_p,
    is_async_p,
    is_dict_of_p,
    is_enum_p,
    is_even_p,
    is_falsy_p,
    is_finite_p,
    is_frozendict_of_p,
    is_frozenset_of_p,
    is_inf_p,
    is_int_enum_p,
    is_int_p,
    is_lambda_p,
    is_list_of_p,
    is_named_tuple_p,
    is_nan_p,
    is_none_p,
    is_normal_p,
    is_not_none_p,
    is_odd_p,
    is_same_p,
    is_set_of_p,
    is_str_p,
    is_subclass_p,
    is_subnormal_p,
    is_truthy_p,
    is_tuple_of_p,
    le_p,
    lt_p,
    mutual_recur_p,
    not_in_p,
    recur_p,
)
from predicate.integrations.hypothesis import from_predicate, from_predicate_false, given_predicate
from predicate.type_var_predicate import ConstrainedTypeVarPredicate, FreeTypeVarPredicate

_mutual_up = mutual_recur_p(predicate_n=lambda x: (gt_p(x), _mutual_down))
_mutual_down = mutual_recur_p(predicate_n=lambda x: (lt_p(x), _mutual_up))
_mutual_up_down = _mutual_up

predicates = [
    recur_p(predicate_n=ge_p),
    recur_p(predicate_n=lambda x: eq_p(x + 1), predicate_1=ge_p(0)),
    _mutual_up_down,
    is_lambda_p,
    is_async_p,
    is_named_tuple_p,
    count_p(ge_p(0), eq_p(2)),
    count_p(is_int_p, ge_p(1) & lt_p(4)),
    exactly_one_p(is_str_p),
    is_even_p,
    is_odd_p,
    is_finite_p,
    is_inf_p,
    is_nan_p,
    is_normal_p,
    is_subnormal_p,
    is_enum_p,
    is_int_enum_p,
    is_subclass_p(int),
    is_same_p(ge_p(1)),
    eq_p(5),
    ge_p(0),
    gt_p(0),
    le_p(0),
    lt_p(0),
    ge_p(0) & lt_p(100),
    gt_p(0) & le_p(100) & ge_p(10),
    ge_p(0.5) & lt_p(1.5),
    gt_p(0.0) & lt_p(1.0),
    lt_p(0) | gt_p(100),
    ge_p(0) & is_even_p,
    ge_p("b"),
    is_int_p,
    is_int_p | is_str_p,
    is_int_p & ge_p(0),
    all_p(is_int_p),
    all_p(ge_p(0) & lt_p(10)),
    all_p(all_p(is_str_p)),
    any_p(ge_p(0)),
    any_p(is_int_p),
    ~ge_p(0),
    ~eq_p(5),
    ~is_int_p,
    ~~ge_p(0),
    ~(ge_p(0) & lt_p(10)),
    ~(lt_p(0) | gt_p(100)),
    ~all_p(is_int_p),
    ~any_p(is_int_p),
    ge_p(0) & ~is_even_p,
    all_p(~eq_p(0)),
    is_list_of_p(is_int_p),
    is_list_of_p(ge_p(0) & lt_p(10)),
    is_set_of_p(is_int_p),
    is_set_of_p(ge_p(0) & lt_p(10)),
    is_dict_of_p(("name", is_str_p)),
    is_dict_of_p(("name", is_str_p), ("age", ge_p(0))),
    is_dict_of_p((is_str_p, ge_p(0))),
    is_list_of_p(is_dict_of_p(("name", is_str_p))),
    is_tuple_of_p(is_int_p, is_str_p),
    is_tuple_of_p(ge_p(0) & lt_p(10), is_list_of_p(is_int_p)),
    is_tuple_of_p(),
    is_frozenset_of_p(is_int_p),
    is_frozenset_of_p(ge_p(0) & lt_p(10)),
    in_p({1, 2, 3}),
    in_p("abc"),
    in_p([1, "a", None]),
    not_in_p({1, 2, 3}),
    is_none_p,
    is_not_none_p,
    is_truthy_p,
    is_falsy_p,
    always_true_p,
    ge_p(0) ^ lt_p(10),
    is_int_p ^ ge_p(0),
    all_p(is_none_p | is_int_p),
    ~is_none_p,
    ~is_truthy_p,
    FreeTypeVarPredicate(),
    ConstrainedTypeVarPredicate(is_int_p, is_str_p),
    accepts_p(eq_p(2)),
    accepts_p(eq_p(2) | eq_p("a")),
]


@pytest.mark.parametrize("predicate", predicates, ids=repr)
def test_from_predicate_satisfies_predicate(predicate):
    @settings(max_examples=50)
    @given(from_predicate(predicate))
    def check(x):
        assert predicate(x)

    check()


def test_from_predicate_merges_bounds():
    @given(from_predicate(ge_p(0) & lt_p(2)))
    def check(x):
        assert x in (0, 1)

    check()


def test_from_predicate_unsatisfiable_bounds():
    assert from_predicate(ge_p(10) & lt_p(5)).is_empty
    assert from_predicate(gt_p(3) & lt_p(4)).is_empty


def test_from_predicate_unknown_type():
    with pytest.raises(TypeError, match="Can't derive a strategy for fn_p"):
        from_predicate(fn_p(lambda x: x > 0))


@given_predicate(ge_p(0) & lt_p(100))
def test_given_predicate_positional(x):
    assert 0 <= x < 100


@given_predicate(x=ge_p(0), y=lt_p(0))
def test_given_predicate_keyword(x, y):
    assert x >= 0 > y


@pytest.fixture(scope="module")
def limit():
    return 10


@settings(max_examples=20)
@given_predicate(x=ge_p(0))
def test_given_predicate_with_settings(x):
    assert x >= 0


@given_predicate(x=ge_p(0))
def test_given_predicate_with_fixture(limit, x):
    assert limit == 10 and x >= 0


def test_from_frozendict_of_unsupported_before_3_15():
    assert sys.version_info >= (3, 15) or from_predicate(is_frozendict_of_p(("x", is_int_p))).is_empty


@pytest.mark.skipif(sys.version_info < (3, 15), reason="frozendict is a builtin from Python 3.15")
@given_predicate(is_frozendict_of_p(("name", is_str_p), ("age", ge_p(0))))
def test_from_frozendict_of(x):
    assert isinstance(x, frozendict) and x  # noqa: F821


def test_from_always_false_is_empty():
    assert from_predicate(always_false_p).is_empty


def test_from_in_p_only_generates_members():
    @given_predicate(in_p({1, 2, 3}))
    def check(x):
        assert x in {1, 2, 3}

    check()


def test_from_in_p_empty_is_empty():
    assert from_predicate(in_p(set())).is_empty


false_predicates = [
    eq_p(5),
    ge_p(0),
    ge_p(0) & lt_p(100),
    lt_p(0) | gt_p(100),
    ~ge_p(0),
    is_int_p,
    is_even_p,
    is_odd_p,
    all_p(is_int_p),
    any_p(is_int_p),
    is_none_p,
    in_p({1, 2, 3}),
]


@pytest.mark.parametrize("predicate", false_predicates, ids=repr)
def test_from_predicate_false_does_not_satisfy_predicate(predicate):
    @settings(max_examples=30)
    @given(from_predicate_false(predicate))
    def check(x):
        assert not predicate(x)

    check()


@settings(max_examples=20)
@given_predicate(implies_p(ge_p(5)))
def test_given_predicate_implies_p(p):
    assert implies_p(ge_p(5))(p)
