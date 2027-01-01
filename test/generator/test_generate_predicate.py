import pytest
from more_itertools import consume, take

from predicate import (
    always_false_p,
    always_true_p,
    is_async_p,
    is_falsy_p,
    is_lambda_p,
    is_named_tuple_p,
    is_none_p,
    is_not_none_p,
    is_predicate_of_p,
    is_regex_p,
    is_truthy_p,
)
from predicate.all_predicate import AllPredicate
from predicate.and_predicate import AndPredicate
from predicate.any_predicate import AnyPredicate
from predicate.eq_predicate import EqPredicate
from predicate.ge_predicate import GePredicate
from predicate.generator.generate_predicate import (
    generate_all_predicates,
    generate_and_predicates,
    generate_any_predicates,
    generate_eq_predicates,
    generate_ge_le_predicates,
    generate_ge_lt_predicates,
    generate_gt_le_predicates,
    generate_gt_lt_predicates,
    generate_not_predicates,
    generate_predicate,
    generate_set_of_predicates,
)
from predicate.gt_predicate import GtPredicate
from predicate.in_predicate import InPredicate
from predicate.le_predicate import LePredicate
from predicate.lt_predicate import LtPredicate
from predicate.ne_predicate import NePredicate
from predicate.not_in_predicate import NotInPredicate
from predicate.not_predicate import NotPredicate
from predicate.or_predicate import OrPredicate
from predicate.range_predicate import GeLePredicate, GeLtPredicate, GtLePredicate, GtLtPredicate
from predicate.set_of_predicate import SetOfPredicate
from predicate.spec.exercise import exercise
from predicate.tee_predicate import TeePredicate
from predicate.xor_predicate import XorPredicate

AMOUNT_TO_GENERATE = 100


@pytest.mark.parametrize("predicate_type", (AndPredicate, OrPredicate, XorPredicate))
@pytest.mark.parametrize("klass", (int, str, float))
def test_generate_and_predicate(predicate_type, klass):
    generator = generate_predicate(predicate_type, max_depth=2, klass=klass)
    predicates = take(AMOUNT_TO_GENERATE, generator)

    assert predicates

    is_klass_predicate = is_predicate_of_p(klass)

    # invariants over generated samples
    assert all(isinstance(predicate, predicate_type) for predicate in predicates)
    assert all(is_klass_predicate(predicate) for predicate in predicates)


@pytest.mark.parametrize("klass", (int, str, float))
def test_generate_not_predicate(klass):
    generator = generate_predicate(NotPredicate, max_depth=2, klass=klass)
    predicates = take(AMOUNT_TO_GENERATE, generator)

    assert predicates

    is_klass_predicate = is_predicate_of_p(klass)

    # invariants over generated samples
    assert all(isinstance(predicate, NotPredicate) for predicate in predicates)
    assert all(is_klass_predicate(predicate) for predicate in predicates)


@pytest.mark.parametrize(
    "predicate_type",
    (
        EqPredicate,
        GeLePredicate,
        GeLtPredicate,
        GePredicate,
        GtPredicate,
        GtLePredicate,
        GtLtPredicate,
        InPredicate,
        LePredicate,
        LtPredicate,
        NePredicate,
        NotInPredicate,
    ),
)
@pytest.mark.parametrize("klass", (int, str, float))
def test_generate_basic_predicate(predicate_type, klass):
    generator = generate_predicate(predicate_type, max_depth=1, klass=klass)
    predicates = take(AMOUNT_TO_GENERATE, generator)

    assert predicates

    is_klass_predicate = is_predicate_of_p(klass)

    # invariants over generated samples
    assert all(isinstance(predicate, predicate_type) for predicate in predicates)
    assert all(is_klass_predicate(predicate) for predicate in predicates)


@pytest.mark.parametrize(
    ("predicate_type", "generate_func"),
    [
        (AllPredicate, generate_all_predicates),
        (AnyPredicate, generate_any_predicates),
    ],
)
@pytest.mark.parametrize("klass", (str,))
def test_generate_all_predicate(predicate_type, generate_func, klass):
    generator = generate_func(max_depth=2, klass=klass)

    predicates = take(AMOUNT_TO_GENERATE, generator)

    assert predicates

    is_klass_predicate = is_predicate_of_p(klass)

    # invariants over generated samples
    assert all(isinstance(predicate, predicate_type) for predicate in predicates)
    assert all(is_klass_predicate(predicate) for predicate in predicates)


@pytest.mark.parametrize("klass", (int,))
def test_generate_set_of_predicate(klass):
    predicate_type = SetOfPredicate
    generator = generate_set_of_predicates(max_depth=1, klass=klass)

    predicates = take(AMOUNT_TO_GENERATE, generator)

    assert predicates

    is_element_predicate = is_predicate_of_p(klass)
    is_set_predicate = is_predicate_of_p(set)

    # invariants over generated samples
    assert all(isinstance(predicate, predicate_type) for predicate in predicates)
    assert all(is_set_predicate(predicate) for predicate in predicates)
    assert all(is_element_predicate(predicate.predicate) for predicate in predicates)


@pytest.mark.parametrize(
    "generate_func",
    [generate_ge_le_predicates, generate_ge_lt_predicates, generate_gt_le_predicates, generate_gt_lt_predicates],
)
def test_generate_range_predicates_are_callable(generate_func):
    predicates = take(10, generate_func(max_depth=1, klass=int))
    assert predicates
    # invariants over generated samples; calling the predicate must not raise: upper=None would cause TypeError
    assert all(isinstance(predicate(predicate.lower), bool) for predicate in predicates)
    assert all(isinstance(predicate(predicate.upper), bool) for predicate in predicates)


@pytest.mark.parametrize("generate_func", (generate_all_predicates, generate_any_predicates))
@pytest.mark.parametrize("klass", (int, float, bool))
def test_generate_all_any_predicates_need_an_iterable_class(generate_func, klass):
    assert take(3, generate_func(max_depth=2, klass=klass)) == []


def test_generate_any_predicates_depth_zero():
    assert list(take(3, generate_any_predicates(max_depth=0, klass=int))) == []


def test_generate_set_of_predicates_depth_zero():
    assert list(take(3, generate_set_of_predicates(max_depth=0, klass=int))) == []


@pytest.mark.parametrize(
    "predicate",
    (
        always_false_p,
        always_true_p,
        is_async_p,
        is_falsy_p,
        is_lambda_p,
        is_named_tuple_p,
        is_none_p,
        is_not_none_p,
        is_regex_p,
        is_truthy_p,
    ),
)
def test_generate_constant_predicate(predicate):
    assert take(3, generate_predicate(type(predicate), max_depth=1, klass=int)) == [predicate] * 3


def test_generate_any_predicate_via_registry():
    predicates = take(5, generate_predicate(AnyPredicate, max_depth=2, klass=str))
    assert predicates
    assert all(isinstance(predicate, AnyPredicate) for predicate in predicates)


def test_generate_unknown_predicate():
    with pytest.raises(ValueError, match="No generator found for <class 'predicate.tee_predicate.TeePredicate'>"):
        take(1, generate_predicate(TeePredicate, max_depth=1, klass=int))


@pytest.mark.parametrize(
    "generate_func",
    (
        generate_all_predicates,
        generate_any_predicates,
        generate_set_of_predicates,
        generate_eq_predicates,
        generate_and_predicates,
        generate_not_predicates,
    ),
)
@pytest.mark.parametrize("attempt", range(5))  # repeated: one draw of generated classes could be lucky
def test_generators_can_be_exercised_from_their_annotation(generate_func, attempt):
    # klass is annotated with the classes the generators support, so exercise draws no unsupported class
    assert len(list(exercise(generate_func, None, 10))) == 10


def test_generate_predicate_is_exercisable():
    # the annotation only allows predicate types that have a generator, so exercising never meets an unknown type
    consume(exercise(generate_predicate, None, 30))
