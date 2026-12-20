import io
import sys
import tempfile
from collections.abc import (
    Collection,
    Iterable,
    Mapping,
    MutableMapping,
    MutableSequence,
    MutableSet,
    Reversible,
    Sequence,
    Set,
)
from typing import IO, AbstractSet, Any, BinaryIO, LiteralString, Never, NoReturn, TextIO, Tuple

import pytest
from more_itertools import take

from predicate import generate_false, generate_true
from predicate.spec.annotation import annotation_to_predicate


@pytest.mark.parametrize(
    ("annotation", "value", "expected"),
    [
        (set[int], {1, 2, 3}, True),
        (set[int], {"a", "b"}, False),
        (set[int], [1, 2, 3], False),
        (dict[str, int], {}, True),
        (dict[str, int], {"a": 1}, True),
        (dict[str, int], {"a": "b"}, False),
        (dict[str, int], [], False),
        (frozenset[int], frozenset({1, 2, 3}), True),
        (frozenset[int], frozenset({"a", "b"}), False),
        (frozenset[int], {1, 2, 3}, False),
        (Never, None, False),
        (Never, 1, False),
        (NoReturn, None, False),
        (NoReturn, 1, False),
        (LiteralString, "abc", True),
        (LiteralString, 1, False),
    ],
)
def test_annotation_to_predicate_builtin_types(annotation, value, expected):
    assert annotation_to_predicate(annotation)(value) is expected


@pytest.mark.skipif(sys.version_info < (3, 15), reason="frozendict arrives in Python 3.15")
def test_annotation_to_predicate_frozendict():
    predicate = annotation_to_predicate(frozendict[str, int])  # noqa: F821

    assert predicate(frozendict({"a": 1})) is True  # noqa: F821
    assert predicate(frozendict({"a": "b"})) is False  # noqa: F821
    assert predicate({"a": 1}) is False


@pytest.mark.parametrize(
    ("annotation", "value", "expected"),
    [
        (float, 1, True),
        (float, 1.5, True),
        (float, "1", False),
        (complex, 1, True),
        (complex, 1.5, True),
        (complex, 1j, True),
        (int, 1.5, False),
    ],
)
def test_annotation_to_predicate_numeric_tower(annotation, value, expected):
    assert annotation_to_predicate(annotation)(value) is expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [(1, True), ("a", True), (None, True), (1.5, False)],
)
def test_annotation_to_predicate_union_of_three(value, expected):
    assert annotation_to_predicate(int | str | None)(value) is expected


@pytest.mark.parametrize(
    ("annotation", "value", "expected"),
    [
        (tuple[int, ...], (), True),
        (tuple[int, ...], (1, 2, 3), True),
        (tuple[int, ...], (1, "x"), False),
        (tuple[int, ...], [1, 2], False),
        (Tuple[str, ...], ("a",), True),
        (Tuple[str, ...], (1,), False),
        (tuple[()], (), True),
        (tuple[()], (1,), False),
        (tuple[()], [], False),
        (Tuple[()], (), True),
        (Tuple[()], (1,), False),
        (Tuple, (1, "x"), True),
        (tuple[int, str], (1, "x"), True),
        (tuple[int, str], (1, 2), False),
    ],
)
def test_annotation_to_predicate_tuple(annotation, value, expected):
    assert annotation_to_predicate(annotation)(value) is expected


@pytest.mark.parametrize(
    ("annotation", "value", "expected"),
    [
        (list[int], [1, 2], True),
        (list[int], [], True),
        (list[int], ["a"], False),
    ],
)
def test_annotation_to_predicate_list_checks_elements(annotation, value, expected):
    assert annotation_to_predicate(annotation)(value) is expected


TUPLE_ANNOTATIONS = [tuple[int, ...], tuple[()]]


@pytest.mark.parametrize("annotation", TUPLE_ANNOTATIONS)
def test_generate_true_tuple_satisfies_predicate(annotation):
    predicate = annotation_to_predicate(annotation)

    # generated samples, one invariant
    assert all(predicate(value) for value in take(10, generate_true(predicate)))


@pytest.mark.parametrize("annotation", TUPLE_ANNOTATIONS)
def test_generate_false_tuple_violates_predicate(annotation):
    predicate = annotation_to_predicate(annotation)

    # generated samples, one invariant
    assert not any(predicate(value) for value in take(10, generate_false(predicate)))


@pytest.mark.parametrize(
    ("annotation", "value", "expected"),
    [
        (Sequence[int], [1, 2], True),
        (Sequence[int], (1, 2), True),
        (Sequence[int], [], True),
        (Sequence[int], [1, "x"], False),
        (Sequence[int], {1, 2}, False),
        (MutableSequence[int], (1, 2), False),
        (Collection[int], {1, 2}, True),
        (Collection[int], {"x"}, False),
        (Set[int], frozenset({1}), True),
        (Set[int], {"x"}, False),
        (AbstractSet[int], {1}, True),
        (MutableSet[int], frozenset({1}), False),
        (Mapping[str, int], {}, True),
        (Mapping[str, int], {"a": 1}, True),
        (Mapping[str, int], {"a": "b"}, False),
        (Mapping[str, int], [("a", 1)], False),
        (MutableMapping[str, int], {"a": 1}, True),
        (Sequence, ["x"], True),
        (Reversible[int], [1, 2], True),
        (Reversible[int], [1, "x"], False),
        (Reversible[int], {1, 2}, False),
    ],
)
def test_annotation_to_predicate_abc_generics(annotation, value, expected):
    assert annotation_to_predicate(annotation)(value) is expected


ABC_ANNOTATIONS = [
    Sequence[int],
    Sequence[str],
    MutableSequence[int],
    Collection[int],
    Set[str],
    MutableSet[int],
    Mapping[int, str],
    MutableMapping[str, int],
    Sequence[Sequence[int]],
    Reversible[int],
]


@pytest.mark.parametrize("annotation", ABC_ANNOTATIONS)
def test_generate_true_abc_generic_satisfies_predicate(annotation):
    predicate = annotation_to_predicate(annotation)

    # generated samples, one invariant
    assert all(predicate(value) for value in take(10, generate_true(predicate)))


@pytest.mark.parametrize("annotation", ABC_ANNOTATIONS)
def test_generate_false_abc_generic_violates_predicate(annotation):
    predicate = annotation_to_predicate(annotation)

    # generated samples, one invariant
    assert not any(predicate(value) for value in take(10, generate_false(predicate)))


def test_exercise_variadic_tuple(exercised):
    def total(values: tuple[int, ...]) -> int:
        return sum(values)

    assert exercised(total)


def test_exercise_reversible(exercised):
    def last(values: Reversible[int]) -> int | None:
        return next(reversed(values), None)  # type: ignore[call-overload]

    assert exercised(last)


def test_exercise_abc_generics(exercised):
    def count(values: Sequence[str], lookup: Mapping[str, int]) -> int:
        return sum(lookup.get(value, 0) for value in values)

    assert exercised(count)


@pytest.mark.parametrize(
    ("annotation", "item_check"),
    [
        (Iterable[str], lambda item: isinstance(item, str)),
        (Iterable[tuple[str, int]], lambda item: isinstance(item, tuple) and isinstance(item[0], str)),
    ],
)
def test_generate_iterable_items_have_the_item_type(annotation, item_check):
    # #372: Iterable[X] generated items of any type, e.g. ints for Iterable[str]
    items = [item for value in take(10, generate_true(annotation_to_predicate(annotation))) for item in value]

    assert items
    # generated samples, one invariant
    assert all(item_check(item) for item in items)


def test_exercise_iterable_of_str(exercised):
    def shout(words: Iterable[str]) -> str:
        return " ".join(word.upper() for word in words)

    assert len(exercised(shout, n=5)) == 5


def test_annotation_to_predicate_iterable_doesnt_consume_iterators():
    # Checking the items would use up an iterator argument before the function gets it
    values = iter([1, 2, 3])

    assert annotation_to_predicate(Iterable[int])(values)
    assert list(values) == [1, 2, 3]


@pytest.mark.parametrize("value", [None, 1, object()])
def test_annotation_to_predicate_object_accepts_everything(value):
    assert annotation_to_predicate(object)(value)


def test_exercise_object_parameter(exercised):
    def describe(x: object) -> str:
        return type(x).__name__

    assert exercised(describe)


IO_ANNOTATIONS = [IO[bytes], BinaryIO, IO[str], TextIO, IO, IO[Any]]


@pytest.mark.parametrize(
    "annotation, value",
    [
        (IO[bytes], io.BytesIO()),
        (IO[bytes], tempfile.SpooledTemporaryFile()),  # noqa: SIM115
        (BinaryIO, io.BytesIO()),
        (IO[str], io.StringIO()),
        (TextIO, io.StringIO()),
        (IO, io.BytesIO()),
        (IO, io.StringIO()),
        (IO[Any], io.BytesIO()),
        (IO[Any], io.StringIO()),
    ],
)
def test_annotation_to_predicate_io_accepts(annotation, value):
    assert annotation_to_predicate(annotation)(value)


@pytest.mark.parametrize(
    "annotation, value",
    [
        (IO[bytes], io.StringIO()),
        (IO[bytes], b"x"),
        (BinaryIO, io.StringIO()),
        (IO[str], io.BytesIO()),
        (IO[str], "x"),
        (TextIO, io.BytesIO()),
        (IO, "x"),
        (IO[Any], b"x"),
    ],
)
def test_annotation_to_predicate_io_rejects(annotation, value):
    assert not annotation_to_predicate(annotation)(value)


@pytest.mark.parametrize("annotation", IO_ANNOTATIONS)
def test_generate_io_satisfies_predicate(annotation):
    predicate = annotation_to_predicate(annotation)

    # generated samples, one invariant
    assert all(predicate(value) for value in take(10, generate_true(predicate)))


def test_exercise_io(exercised):
    def read_all(stream: IO[bytes]) -> IO[bytes]:
        stream.read()
        return stream

    assert len(exercised(read_all, n=5)) == 5
