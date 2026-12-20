import io
from collections.abc import Callable, Iterable
from typing import Any, TypeVar

import pytest
from more_itertools import take

from predicate import always_true_p, generate_true, is_int_p, is_str_p
from predicate.spec.annotation import annotation_to_predicate

T = TypeVar("T")
BoundT = TypeVar("BoundT", bound=int)
ConstrainedT = TypeVar("ConstrainedT", int, str)
ForwardBoundT = TypeVar("ForwardBoundT", bound="io.BytesIO")


TYPE_OF_ANNOTATIONS = [
    type[T],
    type[BoundT],
    type[ConstrainedT],
    type[ForwardBoundT],
    type[None],
    type[int | str],
    type[Any],
    type[list[int]],
]


@pytest.mark.parametrize(
    "annotation, value",
    [
        (type[T], int),
        (type[T], str),
        (type[T], object),
        (type[BoundT], int),
        (type[BoundT], bool),
        (type[ConstrainedT], int),
        (type[ConstrainedT], bool),
        (type[ConstrainedT], str),
        (type[ForwardBoundT], io.BytesIO),
        (type[None], type(None)),
        (type[int | str], int),
        (type[int | str], bool),
        (type[int | str], str),
        (type[Any], int),
        (type[Any], object),
        (type[list[int]], list),
    ],
)
def test_annotation_to_predicate_type_of_type_var_accepts(annotation, value):
    assert annotation_to_predicate(annotation)(value)


@pytest.mark.parametrize(
    "annotation, value",
    [
        (type[T], 3),
        (type[T], "a"),
        (type[BoundT], str),
        (type[BoundT], 3),
        (type[ConstrainedT], float),
        (type[ConstrainedT], 3),
        (type[ForwardBoundT], io.StringIO),
        (type[ForwardBoundT], 3),
        (type[None], int),
        (type[None], None),
        (type[int | str], float),
        (type[int | str], 3),
        (type[Any], 3),
        (type[list[int]], tuple),
        (type[list[int]], [1]),
    ],
)
def test_annotation_to_predicate_type_of_type_var_rejects(annotation, value):
    assert not annotation_to_predicate(annotation)(value)


@pytest.mark.parametrize("annotation", TYPE_OF_ANNOTATIONS)
def test_generate_type_of_type_var_satisfies_predicate(annotation):
    predicate = annotation_to_predicate(annotation)

    # generated samples, one invariant
    assert all(predicate(value) for value in take(20, generate_true(predicate)))


def test_exercise_type_of_type_var(exercised):
    def name(cls: type[BoundT]) -> str:
        assert issubclass(cls, int)
        return cls.__name__

    assert len(exercised(name, n=5)) == 5


def _item_types(value):
    return {type(item) for item in (value.values() if isinstance(value, dict) else value)}


@pytest.mark.parametrize(
    "annotation",
    [list[T], Iterable[T], set[T], dict[str, T], list[ConstrainedT], list[BoundT]],  # type: ignore[valid-type]
)
def test_generate_type_var_collection_items_share_one_type(annotation):
    # #375: a type variable is one type per call, and a mixed list can't be sorted
    values = take(100, generate_true(annotation_to_predicate(annotation)))

    # generated samples, one invariant
    assert all(len(_item_types(value)) <= 1 for value in values)


def test_generate_constrained_type_var_uses_each_constraint():
    values = take(100, generate_true(annotation_to_predicate(list[ConstrainedT])))

    assert set().union(*(_item_types(value) for value in values)) == {int, str}


def test_type_var_predicates_equal_the_checking_predicates():
    # Only generation differs: checking, repr and equality stay as they were
    assert annotation_to_predicate(T) == always_true_p
    assert repr(annotation_to_predicate(T)) == "always_true_p"
    assert annotation_to_predicate(ConstrainedT) == is_int_p | is_str_p
    assert repr(annotation_to_predicate(ConstrainedT)) == "is_int_p | is_str_p"


def test_exercise_sort_of_type_var(exercised):
    def smallest(values: Iterable[T]) -> list[T]:
        return sorted(values)[:1]  # type: ignore[type-var]  # a free T, as in natsort's natsorted

    assert len(exercised(smallest, n=10)) == 10


CallableT = TypeVar("CallableT", bound=Callable[..., Any])
StringBoundT = TypeVar("StringBoundT", bound="int")


TYPE_VAR_ANNOTATIONS = [T, BoundT, ConstrainedT, StringBoundT, CallableT]


@pytest.mark.parametrize(
    "annotation, value",
    [
        (T, 1),
        (T, "a"),
        (T, None),
        (BoundT, 1),
        (BoundT, -5),
        (ConstrainedT, 1),
        (ConstrainedT, "a"),
        (StringBoundT, 1),
        (CallableT, len),
        (CallableT, lambda: 0),
    ],
)
def test_annotation_to_predicate_type_var_accepts(annotation, value):
    assert annotation_to_predicate(annotation)(value)


@pytest.mark.parametrize(
    "annotation, value",
    [
        (BoundT, "a"),
        (BoundT, 1.5),
        (ConstrainedT, 1.5),
        (ConstrainedT, None),
        (StringBoundT, "a"),
        (CallableT, 1),
        (CallableT, "a"),
    ],
)
def test_annotation_to_predicate_type_var_rejects(annotation, value):
    assert not annotation_to_predicate(annotation)(value)


@pytest.mark.parametrize("annotation", TYPE_VAR_ANNOTATIONS)
def test_generate_type_var_satisfies_predicate(annotation):
    predicate = annotation_to_predicate(annotation)

    # generated samples, one invariant
    assert all(predicate(value) for value in take(20, generate_true(predicate)))


def test_exercise_type_var_bound(exercised):
    def decorate(f: CallableT) -> CallableT:
        assert callable(f)
        return f

    assert len(exercised(decorate, n=5)) == 5
