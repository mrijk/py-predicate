from dataclasses import dataclass
from typing import Any, TypeVar, get_type_hints

import pytest
from more_itertools import take

from predicate.generator.generate_true import generate_true
from predicate.result import Error, Ok, unwrap
from predicate.spec.annotation import annotation_to_predicate

E = TypeVar("E", bound=BaseException)


@dataclass
class Box[T]:
    value: T


@dataclass
class Pair[K, V]:
    key: K
    value: V


def generated(annotation, n=30):
    return take(n, generate_true(annotation_to_predicate(annotation)))


@pytest.mark.parametrize(
    "annotation, attribute, klass",
    [
        (Box[int], "value", int),
        (Box[str], "value", str),
        (Box[float], "value", (int, float)),  # as for a plain float annotation, an int is acceptable
        (Pair[int, str], "key", int),
        (Pair[int, str], "value", str),
        (Pair[str, int], "key", str),
        (Pair[str, int], "value", int),
        (Ok[int], "value", int),
        (Error[str], "error", str),
        (Error[ValueError], "error", ValueError),
        (Error[E], "error", BaseException),  # a TypeVar with a bound
    ],
)
def test_generic_class_is_built_with_its_type_arguments(annotation, attribute, klass):
    values = generated(annotation)

    assert values
    assert all(isinstance(getattr(value, attribute), klass) for value in values)


def test_nested_type_argument():
    values = generated(Box[list[int]])

    assert values
    assert all(isinstance(value.value, list) for value in values)
    assert all(isinstance(item, int) for value in values for item in value.value)


@pytest.mark.parametrize("annotation", [Box, Box[Any]], ids=["unparameterized", "Any"])
def test_generic_class_without_a_specific_type_argument_still_generates(annotation):
    values = generated(annotation)

    assert values
    assert all(isinstance(value, Box) for value in values)


def test_error_of_unwrap_holds_an_exception():
    # unwrap[T, E: BaseException](result: Result[T, E]): the bound used to be lost, so it got ints, strings, ...
    errors = [value for value in generated(get_type_hints(unwrap)["result"], n=60) if isinstance(value, Error)]

    assert errors
    assert all(isinstance(error.error, BaseException) for error in errors)
