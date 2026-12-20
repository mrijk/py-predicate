from collections.abc import Callable, Generator, Iterator

import pytest
from more_itertools import take

from predicate import generate_false, generate_true
from predicate.spec.annotation import annotation_to_predicate


@pytest.mark.parametrize(
    ("annotation", "returns"),
    [
        (Callable[[str], str], str),
        (Callable[..., int], int),
        (Callable[[str], list[int]], list),
        (Callable[[str], None], type(None)),
    ],
)
def test_generate_callable_returns_its_return_type(annotation, returns):
    # #296: generated callables returned None or 0, whatever the annotation said
    functions = take(25, generate_true(annotation_to_predicate(annotation)))

    # generated samples, one invariant
    assert all(isinstance(function("x"), returns) for function in functions)


def test_generate_callable_returns_fresh_values():
    function = take(1, generate_true(annotation_to_predicate(Callable[[str], int])))[0]

    # sampling: 20 calls are enough to see more than one distinct value
    assert len({function("x") for _ in range(20)}) > 1


def test_exercise_with_typed_key_function(exercised):
    def join_keys(words: list[str], key: Callable[[str], str]) -> str:
        return "".join(key(word) for word in words)

    assert len(exercised(join_keys, n=5)) == 5


ITERATOR_ANNOTATIONS = [Iterator[int], Generator[str, None, None], Iterator]


@pytest.mark.parametrize("annotation", ITERATOR_ANNOTATIONS)
def test_generate_true_iterator_satisfies_predicate(annotation):
    predicate = annotation_to_predicate(annotation)

    # generated samples, one invariant
    assert all(predicate(value) for value in take(10, generate_true(predicate)))


@pytest.mark.parametrize("annotation", ITERATOR_ANNOTATIONS)
def test_generate_false_iterator_violates_predicate(annotation):
    predicate = annotation_to_predicate(annotation)

    # generated samples, one invariant
    assert not any(predicate(value) for value in take(10, generate_false(predicate)))


@pytest.mark.parametrize("annotation, item_type", [(Iterator[int], int), (Generator[str, None, None], str)])
def test_generate_iterator_items_have_the_item_type(annotation, item_type):
    items = [item for value in take(10, generate_true(annotation_to_predicate(annotation))) for item in value]

    assert items
    # generated samples, one invariant
    assert all(isinstance(item, item_type) for item in items)


def test_exercise_iterator_argument(exercised):
    def total(numbers: Iterator[int]) -> int:
        return sum(numbers)

    assert len(exercised(total, n=5)) == 5
