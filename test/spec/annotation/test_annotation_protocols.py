from collections.abc import Iterable, Sequence
from typing import Any, Protocol, runtime_checkable

import pytest
from more_itertools import take

from predicate import generate_true
from predicate.spec.annotation import annotation_to_predicate


class _Closer(Protocol):
    def close(self) -> None: ...


@runtime_checkable
class _RuntimeCloser(Protocol):
    def close(self) -> None: ...


class _File:
    def close(self) -> None: ...


@pytest.mark.parametrize(
    "annotation, value",
    [
        pytest.param(_Closer, _File(), id="without-runtime-checkable"),  # #378: members are checked, not isinstance()
        pytest.param(_RuntimeCloser, _File(), id="runtime-checkable"),
        pytest.param(Sequence[_Closer], [_File()], id="collection-of-protocol"),
    ],
)
def test_annotation_to_predicate_protocol_accepts(annotation, value):
    assert annotation_to_predicate(annotation)(value)


@pytest.mark.parametrize(
    "annotation, value",
    [
        pytest.param(_Closer, 3, id="without-runtime-checkable"),
        pytest.param(_RuntimeCloser, 3, id="runtime-checkable"),
        pytest.param(Sequence[_Closer], [3], id="collection-of-protocol"),
    ],
)
def test_annotation_to_predicate_protocol_rejects(annotation, value):
    assert not annotation_to_predicate(annotation)(value)


class _SupportsLT(Protocol):
    def __lt__(self, other: Any, /) -> bool: ...


class _SupportsGT(Protocol):
    def __gt__(self, other: Any, /) -> bool: ...


@pytest.mark.parametrize("item_type", [_SupportsLT, _SupportsGT, _SupportsLT | _SupportsGT])
def test_generated_comparison_protocols_sort_with_floats(item_type):
    # A sort can compare values from either side of the union with each other and with floats (#469).
    predicate = annotation_to_predicate(Iterable[item_type])
    values = [item for batch in take(5, generate_true(predicate)) for item in batch]

    assert values
    assert len(sorted([1.0, *values, -1.0])) == len(values) + 2


def test_generated_comparison_protocol_keeps_other_members():
    class Named(_SupportsLT, Protocol):
        name: str

    predicate = annotation_to_predicate(Named)

    value = next(generate_true(predicate))

    assert predicate(value)
    assert hasattr(value, "name")
