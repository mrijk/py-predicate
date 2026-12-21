import collections.abc
import inspect
import typing
from abc import ABC, abstractmethod
from dataclasses import dataclass
from threading import Condition
from typing import Protocol, runtime_checkable

import pytest
from more_itertools import consume, take

from generator.generate_true.helpers import assert_generated_true
from predicate import (
    exercise,
    generate_true,
    is_callable_p,
    is_instance_p,
)
from predicate.and_predicate import AndPredicate
from predicate.dict_of_predicate import DictOfPredicate
from predicate.generator.generate_true import generate_implements_protocol
from predicate.implements_protocol_predicate import protocol_members
from predicate.in_predicate import InPredicate
from predicate.not_predicate import NotPredicate
from predicate.predicate import Predicate
from predicate.tee_predicate import TeePredicate


@pytest.mark.parametrize(
    "klass",
    [
        Predicate[int],
        typing.Callable,
        typing.Callable[[int], int],
        collections.abc.Callable[[int], int],
        typing.Iterable,
        collections.abc.Iterable[int],
        inspect.Signature,
        type,
    ],
)
def test_generate_true_is_instance_generic(klass):
    assert_generated_true(is_instance_p(klass))


def test_generate_true_is_instance_type_of():
    values = take(5, generate_true(is_instance_p(type[Exception])))

    assert values
    assert all(issubclass(value, Exception) for value in values)


def test_generate_true_is_instance_unknown():
    predicate = is_instance_p(Condition)
    with pytest.raises(ValueError, match="No generator found"):
        take(5, generate_true(predicate))


@pytest.mark.parametrize("predicate_class", [AndPredicate, InPredicate, NotPredicate])
def test_generate_true_is_instance_predicate_subclass(predicate_class):
    values = take(5, generate_true(is_instance_p(predicate_class)))
    assert values
    assert all(isinstance(value, predicate_class) for value in values)


def test_generate_true_is_instance_dict_of_predicate():
    values = take(5, generate_true(is_instance_p(DictOfPredicate)))

    assert values
    assert all(isinstance(value, DictOfPredicate) for value in values)


def test_generate_true_is_instance_predicate_subclass_constructed():
    values = take(5, generate_true(is_instance_p(TeePredicate)))

    assert values
    assert all(isinstance(value, TeePredicate) for value in values)


class DataTypeClass(type):
    pass


class DataType(metaclass=DataTypeClass):
    pass


class NumericType(DataType):
    pass


class Int64(NumericType):
    pass


class String(DataType):
    pass


class Lonely(type):
    pass


def test_generate_true_metaclass_gives_existing_leaf_classes():
    # #357: a metaclass annotation means an existing class with that metaclass, e.g. polars' data types
    values = set(take(100, generate_true(is_instance_p(DataTypeClass))))

    assert values == {Int64, String}


def test_generate_true_metaclass_without_classes():
    with pytest.raises(ValueError, match="no class with this metaclass exists"):
        take(1, generate_true(is_instance_p(Lonely)))


def test_generate_true_type_is_unchanged():
    values = take(10, generate_true(is_instance_p(type)))

    assert values
    assert all(isinstance(value, type) for value in values)


class Point:
    def __init__(self, x: int, y: int = 0, *, label: str | None = None):
        self.x, self.y, self.label = x, y, label


@dataclass
class Segment:
    start: Point
    end: Point


class Plain:
    pass


class Unannotated:
    def __init__(self, x):
        self.x = x


class AlwaysRaises:
    def __init__(self, x: int):
        raise ValueError("never")


class Shape(ABC):
    def __init__(self, size: int):
        self.size = size

    @abstractmethod
    def area(self) -> float: ...


class Shape2D(Shape, ABC):
    pass


class Square(Shape2D):
    def area(self) -> float:
        return self.size**2


class Broken(ABC):
    @abstractmethod
    def run(self) -> None: ...


class AlwaysBroken(Broken):
    def __init__(self, x: int):
        raise ValueError("broken")

    def run(self) -> None: ...


class NoSubclasses(ABC):
    @abstractmethod
    def run(self) -> None: ...


class Node:
    def sql(self) -> str:
        raise NotImplementedError


class Literal(Node):
    def __init__(self, value: int):
        self.value = value

    def sql(self) -> str:
        return str(self.value)


def test_generate_true_callables_have_a_name():
    values = take(30, generate_true(is_callable_p))

    assert values
    assert all(isinstance(value.__name__, str) for value in values)


def test_generate_true_constructed_from_init():
    values = take(10, generate_true(is_instance_p(Point)))
    assert len(values) == 10
    assert all(isinstance(value, Point) and isinstance(value.x, int) for value in values)


def test_generate_true_constructed_without_init():
    values = take(3, generate_true(is_instance_p(Plain)))

    assert values
    assert all(isinstance(value, Plain) for value in values)


def test_generate_true_constructed_dataclass_with_class_fields():
    values = take(5, generate_true(is_instance_p(Segment)))

    assert values
    assert all(isinstance(value.start, Point) and isinstance(value.end, Point) for value in values)


def test_generate_true_constructed_abstract_class_uses_subclass():
    values = take(5, generate_true(is_instance_p(Shape)))

    assert values
    assert all(isinstance(value, Square) for value in values)


def test_generate_true_constructed_informal_abstract_class_uses_subclass():
    values = take(5, generate_true(is_instance_p(Node)))

    assert values
    assert all(isinstance(value, Literal) for value in values)


def test_generate_true_constructed_abstract_subclasses_keep_raising():
    with pytest.raises(ValueError, match=r"its subclasses keep raising \(ValueError: broken\)"):
        take(1, generate_true(is_instance_p(Broken)))


@pytest.mark.parametrize("klass", [Unannotated, NoSubclasses])
def test_generate_true_constructed_not_possible(klass):
    with pytest.raises(ValueError, match="No generator found"):
        take(1, generate_true(is_instance_p(klass)))


def test_generate_true_constructed_constructor_keeps_raising():
    with pytest.raises(ValueError, match=r"constructor keeps raising \(ValueError: never\)"):
        take(1, generate_true(is_instance_p(AlwaysRaises)))


def test_generate_true_is_instance_protocol():
    @runtime_checkable
    class Greeter(Protocol):
        name: str

        def greet(self, who: str) -> str: ...

    values = take(5, generate_true(is_instance_p(Greeter)))

    assert len(values) == 5
    assert all(isinstance(value, Greeter) for value in values)


def test_generate_implements_protocol_is_exercisable():
    # the protocol is annotated as a Protocol, so exercising never draws a plain class such as object
    consume(exercise(generate_implements_protocol, None, 30))


def test_protocol_members_is_exercisable():
    consume(exercise(protocol_members, None, 30))
