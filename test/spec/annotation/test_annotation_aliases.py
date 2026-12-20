from typing import Annotated, NewType

import pytest
from more_itertools import take

from predicate import generate_false, generate_true
from predicate.spec.annotation import annotation_to_predicate

UserId = NewType("UserId", int)
AdminId = NewType("AdminId", UserId)
type IntList = list[int]
type StrDict[V] = dict[str, V]
type Nested = list[Nested] | int
type Items[T] = list[Items[T]] | T


ALIAS_ANNOTATIONS = [
    UserId,
    AdminId,
    list[UserId],
    UserId | None,
    Annotated[int, "metadata"],
    Annotated[IntList, "metadata"],
    IntList,
    StrDict[float],
    Nested,
    Items[int],
]


@pytest.mark.parametrize(
    "annotation, value",
    [
        (UserId, 1),
        (UserId, -5),
        (AdminId, 1),
        (list[UserId], [1, 2]),
        (list[UserId], []),
        (UserId | None, 1),
        (UserId | None, None),
        (Annotated[int, "metadata"], 1),
        (Annotated[IntList, "metadata"], [1]),
        (IntList, [1, 2]),
        (IntList, []),
        (StrDict[float], {"a": 1.5}),
        (StrDict[float], {}),
        (Nested, 1),
        (Nested, []),
        (Nested, [1, [2]]),
        (Items[int], 1),
        (Items[int], []),
        (Items[int], [1, [2]]),
    ],
)
def test_annotation_to_predicate_aliases_accepts(annotation, value):
    assert annotation_to_predicate(annotation)(value)


@pytest.mark.parametrize(
    "annotation, value",
    [
        (UserId, "1"),
        (UserId, 1.5),
        (AdminId, "1"),
        (list[UserId], ["a"]),
        (UserId | None, "1"),
        (Annotated[int, "metadata"], "1"),
        (Annotated[IntList, "metadata"], ["a"]),
        (IntList, ["a"]),
        (IntList, (1,)),
        (StrDict[float], {"a": "x"}),
        (StrDict[float], {1: 1.5}),
        (Nested, "a"),
        (Nested, (1,)),
        (Items[int], "a"),
        (Items[int], (1,)),
    ],
)
def test_annotation_to_predicate_aliases_rejects(annotation, value):
    assert not annotation_to_predicate(annotation)(value)


@pytest.mark.parametrize("annotation", ALIAS_ANNOTATIONS)
def test_generate_true_alias_satisfies_predicate(annotation):
    predicate = annotation_to_predicate(annotation)

    # generated samples, one invariant
    assert all(predicate(value) for value in take(10, generate_true(predicate)))


@pytest.mark.parametrize("annotation", ALIAS_ANNOTATIONS)
def test_generate_false_alias_violates_predicate(annotation):
    predicate = annotation_to_predicate(annotation)

    # generated samples, one invariant
    assert not any(predicate(value) for value in take(10, generate_false(predicate)))


def test_exercise_new_type_return(exercised):
    def normalize(name: str) -> UserId:
        return UserId(len(name))

    assert len(exercised(normalize, n=5)) == 5
